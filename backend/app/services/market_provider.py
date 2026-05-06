from __future__ import annotations

import json
from datetime import datetime
from typing import Any

import pandas as pd
from fastapi import HTTPException


def _load_akshare():
    try:
        import akshare as ak  # type: ignore
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="未安装或无法加载 AkShare，请在 backend 目录执行：pip install -r requirements.txt",
        ) from exc
    return ak


def _to_float(value: Any) -> float | None:
    try:
        if pd.isna(value):
            return None
        if isinstance(value, str):
            value = value.replace(",", "").replace("%", "").strip()
            if value in {"", "-", "--", "None"}:
                return None
        return float(value)
    except Exception:
        return None


def _first_value(row: pd.Series, names: list[str]) -> Any:
    for name in names:
        if name in row.index:
            value = row[name]
            if not pd.isna(value):
                return value
    return None


class AkShareMarketProvider:
    """AkShare 行情源封装。

    仅用于学习和模拟，不作为实盘交易数据可靠性保证。
    """

    def fetch_spot_quotes(self) -> list[dict[str, Any]]:
        ak = _load_akshare()
        try:
            df = ak.stock_zh_a_spot_em()
        except Exception as exc:
            raise HTTPException(status_code=502, detail=f"AkShare 实时行情获取失败：{exc}") from exc

        if df is None or df.empty:
            return []

        quotes: list[dict[str, Any]] = []
        for _, row in df.iterrows():
            symbol = str(_first_value(row, ["代码", "symbol", "证券代码"]) or "").strip()
            if not symbol:
                continue
            quotes.append(self._normalize_spot_row(row))
        return quotes

    def fetch_spot_quote(self, symbol: str) -> dict[str, Any]:
        symbol = symbol.strip()
        quotes = self.fetch_spot_quotes()
        for quote in quotes:
            if quote["symbol"] == symbol:
                return quote
        raise HTTPException(status_code=404, detail=f"未在 AkShare 实时行情中找到标的：{symbol}")

    def fetch_history_daily(
        self,
        symbol: str,
        start_date: str,
        end_date: str,
        adjust: str = "qfq",
    ) -> pd.DataFrame:
        ak = _load_akshare()
        symbol = symbol.strip()
        try:
            df = ak.stock_zh_a_hist(
                symbol=symbol,
                period="daily",
                start_date=start_date.replace("-", ""),
                end_date=end_date.replace("-", ""),
                adjust=adjust or "",
            )
        except Exception as exc:
            raise HTTPException(status_code=502, detail=f"AkShare 历史行情获取失败：{exc}") from exc

        if df is None or df.empty:
            raise HTTPException(status_code=404, detail="AkShare 未返回历史行情数据，请检查股票代码和日期范围")

        rename_map = {
            "日期": "date",
            "开盘": "open",
            "最高": "high",
            "最低": "low",
            "收盘": "close",
            "成交量": "volume",
        }
        missing = [name for name in rename_map if name not in df.columns]
        if missing:
            raise HTTPException(status_code=500, detail=f"AkShare 历史行情字段异常，缺少：{', '.join(missing)}")

        result = df.rename(columns=rename_map)[["date", "open", "high", "low", "close", "volume"]].copy()
        result["date"] = pd.to_datetime(result["date"]).dt.strftime("%Y-%m-%d")
        for column in ["open", "high", "low", "close", "volume"]:
            result[column] = pd.to_numeric(result[column], errors="coerce")
        result = result.dropna(subset=["date", "open", "high", "low", "close", "volume"])
        result = result.sort_values("date").reset_index(drop=True)
        if result.empty:
            raise HTTPException(status_code=404, detail="清洗后历史行情为空")
        return result

    def _normalize_spot_row(self, row: pd.Series) -> dict[str, Any]:
        symbol = str(_first_value(row, ["代码", "symbol", "证券代码"]) or "").strip()
        name = str(_first_value(row, ["名称", "name", "证券简称"]) or "").strip()
        price = _to_float(_first_value(row, ["最新价", "最新", "price", "现价"]))
        change_percent = _to_float(_first_value(row, ["涨跌幅", "涨幅", "change_percent"]))
        change_amount = _to_float(_first_value(row, ["涨跌额", "change_amount"]))
        open_price = _to_float(_first_value(row, ["今开", "开盘", "open"]))
        high_price = _to_float(_first_value(row, ["最高", "high"]))
        low_price = _to_float(_first_value(row, ["最低", "low"]))
        prev_close = _to_float(_first_value(row, ["昨收", "prev_close"]))
        volume = _to_float(_first_value(row, ["成交量", "volume"]))
        amount = _to_float(_first_value(row, ["成交额", "amount"]))

        raw = {str(key): (None if pd.isna(value) else value) for key, value in row.to_dict().items()}
        return {
            "symbol": symbol,
            "name": name,
            "price": price,
            "change_percent": change_percent,
            "change_amount": change_amount,
            "open_price": open_price,
            "high_price": high_price,
            "low_price": low_price,
            "prev_close": prev_close,
            "volume": volume,
            "amount": amount,
            "source": "akshare",
            "quote_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "raw_json": json.dumps(raw, ensure_ascii=False, default=str),
        }
