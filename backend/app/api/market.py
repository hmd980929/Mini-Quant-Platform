from __future__ import annotations

import re
import shutil
from pathlib import Path

import pandas as pd
from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.db import UPLOAD_DIR, get_connection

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
        raise HTTPException(status_code=400, detail="CSV 没有有效行情数据")

    df = df.sort_values("date").reset_index(drop=True)
    return df


@router.post("/upload")
def upload_market_file(
    file: UploadFile = File(...),
    symbol: str = Form(...),
):
    symbol = normalize_symbol(symbol)
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="只支持上传 CSV 文件")

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    target_path = UPLOAD_DIR / f"{symbol}.csv"
    temp_path = UPLOAD_DIR / f"{symbol}.tmp.csv"

    with temp_path.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    df = validate_market_csv(temp_path)
    df.to_csv(target_path, index=False)
    temp_path.unlink(missing_ok=True)

    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO market_file(symbol, filename, row_count, start_date, end_date, updated_at)
            VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(symbol) DO UPDATE SET
                filename = excluded.filename,
                row_count = excluded.row_count,
                start_date = excluded.start_date,
                end_date = excluded.end_date,
                updated_at = CURRENT_TIMESTAMP
            """,
            (
                symbol,
                target_path.name,
                int(len(df)),
                str(df.iloc[0]["date"]),
                str(df.iloc[-1]["date"]),
            ),
        )
        conn.commit()

    return {
        "symbol": symbol,
        "filename": target_path.name,
        "row_count": int(len(df)),
        "start_date": str(df.iloc[0]["date"]),
        "end_date": str(df.iloc[-1]["date"]),
        "message": "上传成功",
    }


@router.get("/list")
def list_market_files():
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, symbol, filename, row_count, start_date, end_date, created_at, updated_at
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
        raise HTTPException(status_code=404, detail="未找到该标的的行情文件，请先上传 CSV")

    df = pd.read_csv(file_path)
    df = df.head(max(min(limit, 100), 1))
    return df.to_dict(orient="records")
