from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

import pandas as pd
from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.db import UPLOAD_DIR, get_connection
from app.schemas.market import HistoryDownloadRequest
from app.services.market_provider import AkShareMarketProvider

router = APIRouter()
REQUIRED_COLUMNS = {"date", "open", "high", "low", "close", "volume"}


def normalize_symbol(symbol: str) -> str:
    symbol = symbol.strip()
    if not symbol:
        raise HTTPException(status_code=400, detail="标的代码不能为空")
    if not re.match(r"^[A-Za-z0-9_.-]+$", symbol):
        raise HTTPException(status_code=400, detail="标的代码只能包含字母、数字、下划线、点和短横线")
    return symbol


def validate_market_csv(file_path: Path) -> pd.DataFrame:
    try:
        df = pd.read_csv(file_path)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"CSV 读取失败：{exc}") from exc
    return clean_market_dataframe(df)


def clean_market_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise HTTPException(status_code=400, detail=f"CSV 缺少必要字段：{', '.join(sorted(missing))}")
    try:
        df["date"] = pd.to_datetime(df["date"]).dt.strftime("%Y-%m-%d")
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"date 字段解析失败：{exc}") from exc
    for column in ["open", "high", "low", "close", "volume"]:
        df[column] = pd.to_numeric(df[column], errors="coerce")
    df = df.dropna(subset=["date", "open", "high", "low", "close", "volume"])
    if df.empty:
        raise HTTPException(status_code=400, detail="行情数据为空")
    return df.sort_values("date").reset_index(drop=True)


def save_market_dataframe(symbol: str, df: pd.DataFrame, source: str) -> dict:
    symbol = normalize_symbol(symbol)
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    target_path = UPLOAD_DIR / f"{symbol}.csv"
    cleaned = clean_market_dataframe(df)
    cleaned.to_csv(target_path, index=False)
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO market_file(symbol, filename, row_count, start_date, end_date, source, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(symbol) DO UPDATE SET
                filename = excluded.filename,
                row_count = excluded.row_count,
                start_date = excluded.start_date,
                end_date = excluded.end_date,
                source = excluded.source,
                updated_at = CURRENT_TIMESTAMP
            """,
            (symbol, target_path.name, int(len(cleaned)), str(cleaned.iloc[0]["date"]), str(cleaned.iloc[-1]["date"]), source),
        )
        conn.commit()
    return {
        "symbol": symbol,
        "filename": target_path.name,
        "row_count": int(len(cleaned)),
        "start_date": str(cleaned.iloc[0]["date"]),
        "end_date": str(cleaned.iloc[-1]["date"]),
        "source": source,
    }


@router.post("/upload")
def upload_market_file(file: UploadFile = File(...), symbol: str = Form(...)):
    symbol = normalize_symbol(symbol)
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="只支持上传 CSV 文件")
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    temp_path = UPLOAD_DIR / f"{symbol}.tmp.csv"
    with temp_path.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    try:
        df = validate_market_csv(temp_path)
        result = save_market_dataframe(symbol, df, source="csv")
    finally:
        temp_path.unlink(missing_ok=True)
    return {**result, "message": "上传成功"}


@router.get("/list")
def list_market_files():
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, symbol, filename, row_count, start_date, end_date, source, created_at, updated_at
            FROM market_file
            ORDER BY updated_at DESC
            """
        ).fetchall()
    return [dict(row) for row in rows]


@router.get("/{symbol}/preview")
def preview_market_file(symbol: str, limit: int = 20):
    symbol = normalize_symbol(symbol)
    file_path = UPLOAD_DIR / f"{symbol}.csv"
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="未找到该标的行情文件，请先上传 CSV 或拉取历史行情")
    df = pd.read_csv(file_path).head(max(min(limit, 100), 1))
    return df.to_dict(orient="records")


@router.get("/realtime/quote/{symbol}")
def get_realtime_quote(symbol: str):
    symbol = normalize_symbol(symbol)
    provider = AkShareMarketProvider()
    quote = provider.fetch_spot_quote(symbol)
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO realtime_quote_cache(
                symbol, name, price, change_percent, change_amount, open_price, high_price, low_price,
                prev_close, volume, amount, source, quote_time, raw_json, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(symbol) DO UPDATE SET
                name = excluded.name,
                price = excluded.price,
                change_percent = excluded.change_percent,
                change_amount = excluded.change_amount,
                open_price = excluded.open_price,
                high_price = excluded.high_price,
                low_price = excluded.low_price,
                prev_close = excluded.prev_close,
                volume = excluded.volume,
                amount = excluded.amount,
                source = excluded.source,
                quote_time = excluded.quote_time,
                raw_json = excluded.raw_json,
                updated_at = CURRENT_TIMESTAMP
            """,
            (
                quote["symbol"], quote["name"], quote["price"], quote["change_percent"], quote["change_amount"],
                quote["open_price"], quote["high_price"], quote["low_price"], quote["prev_close"], quote["volume"],
                quote["amount"], quote["source"], quote["quote_time"], quote["raw_json"],
            ),
        )
        conn.commit()
    public_quote = {k: v for k, v in quote.items() if k != "raw_json"}
    return public_quote


@router.get("/realtime/quotes")
def get_realtime_quotes(limit: int = 50, keyword: str = ""):
    provider = AkShareMarketProvider()
    quotes = provider.fetch_spot_quotes()
    keyword = keyword.strip()
    if keyword:
        quotes = [q for q in quotes if keyword in q.get("symbol", "") or keyword in q.get("name", "")]
    quotes = quotes[: max(min(limit, 300), 1)]
    return [{k: v for k, v in quote.items() if k != "raw_json"} for quote in quotes]


@router.post("/history/download")
def download_history_from_akshare(payload: HistoryDownloadRequest):
    symbol = normalize_symbol(payload.symbol)
    provider = AkShareMarketProvider()
    df = provider.fetch_history_daily(symbol, payload.start_date, payload.end_date, payload.adjust)
    result = save_market_dataframe(symbol, df, source=f"akshare:{payload.adjust or 'none'}")
    return {**result, "message": "AkShare 历史行情已拉取并保存到本地 CSV"}


@router.get("/cache/quotes")
def list_cached_quotes():
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT symbol, name, price, change_percent, change_amount, open_price, high_price, low_price,
                   prev_close, volume, amount, source, quote_time, updated_at
            FROM realtime_quote_cache
            ORDER BY updated_at DESC
            LIMIT 100
            """
        ).fetchall()
    return [dict(row) for row in rows]
