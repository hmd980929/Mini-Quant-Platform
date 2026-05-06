from __future__ import annotations

from typing import Any

import pandas as pd
from fastapi import APIRouter, HTTPException

from app.db import DATA_DIR, UPLOAD_DIR, get_connection
from app.schemas.paper import (
    PaperManualOrderRequest,
    PaperResetRequest,
    PaperRunRequest,
    PaperStepRequest,
)

router = APIRouter()


def _normalize_symbol(symbol: str) -> str:
    symbol = symbol.strip()
    if not symbol:
        raise HTTPException(status_code=400, detail="标的代码不能为空")
    return symbol


def _load_market_data(symbol: str) -> pd.DataFrame:
    file_path = UPLOAD_DIR / f"{symbol}.csv"
    sample_path = DATA_DIR / f"sample_{symbol}.csv"

    if file_path.exists():
        target = file_path
    elif sample_path.exists():
        # 为了让下载后的项目能直接体验，允许读取内置示例行情。
        target = sample_path
    else:
        raise HTTPException(status_code=404, detail="未找到该标的的行情文件，请先上传 CSV")

    try:
        df = pd.read_csv(target)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"行情 CSV 读取失败：{exc}") from exc

    required_columns = {"date", "open", "high", "low", "close", "volume"}
    missing_columns = required_columns - set(df.columns)
    if missing_columns:
        raise HTTPException(status_code=400, detail=f"CSV 缺少必要字段：{', '.join(sorted(missing_columns))}")

    try:
        df["date"] = pd.to_datetime(df["date"]).dt.strftime("%Y-%m-%d")
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"date 字段解析失败：{exc}") from exc

    for column in ["open", "high", "low", "close", "volume"]:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    df = df.dropna(subset=["date", "open", "high", "low", "close", "volume"])
    df = df.sort_values("date").reset_index(drop=True)
    if df.empty:
        raise HTTPException(status_code=400, detail="行情数据为空")
    return df


def _get_session(symbol: str) -> dict[str, Any]:
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM paper_session WHERE symbol = ?", (symbol,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="未找到模拟账户，请先点击重置模拟账户")
    return dict(row)


def _calc_ma_snapshot(df: pd.DataFrame, short_window: int, long_window: int) -> pd.DataFrame:
    result = df.copy()
    result["short_ma"] = result["close"].rolling(short_window).mean()
    result["long_ma"] = result["close"].rolling(long_window).mean()
    return result


def _to_bar(row: pd.Series | None) -> dict[str, Any] | None:
    if row is None:
        return None
    return {
        "date": str(row["date"]),
        "open": round(float(row["open"]), 4),
        "high": round(float(row["high"]), 4),
        "low": round(float(row["low"]), 4),
        "close": round(float(row["close"]), 4),
        "volume": int(row["volume"]),
        "short_ma": None if pd.isna(row.get("short_ma")) else round(float(row["short_ma"]), 4),
        "long_ma": None if pd.isna(row.get("long_ma")) else round(float(row["long_ma"]), 4),
    }


def _place_filled_order(
    *,
    session: dict[str, Any],
    symbol: str,
    side: str,
    quantity: int,
    raw_price: float,
    trade_date: str,
    remark: str,
) -> dict[str, Any]:
    side = side.upper()
    if side not in {"BUY", "SELL"}:
        raise HTTPException(status_code=400, detail="side 只支持 BUY 或 SELL")
    if quantity <= 0:
        raise HTTPException(status_code=400, detail="下单数量必须大于 0")

    session_id = int(session["id"])
    cash = float(session["cash"])
    position = int(session["position"])
    position_cost = float(session["position_cost"])
    fee_rate = float(session["fee_rate"])
    slippage_rate = float(session["slippage_rate"])

    if side == "BUY":
        fill_price = raw_price * (1 + slippage_rate)
        amount = quantity * fill_price
        fee = amount * fee_rate
        total_cost = amount + fee
        if total_cost > cash:
            raise HTTPException(status_code=400, detail="模拟账户现金不足，无法买入")
        next_cash = cash - total_cost
        next_position = position + quantity
        next_position_cost = position_cost + total_cost
        pnl = None
    else:
        if quantity > position:
            raise HTTPException(status_code=400, detail="模拟持仓不足，无法卖出")
        fill_price = raw_price * (1 - slippage_rate)
        amount = quantity * fill_price
        fee = amount * fee_rate
        avg_cost = position_cost / position if position > 0 else 0
        cost_to_sell = avg_cost * quantity
        pnl = amount - fee - cost_to_sell
        next_cash = cash + amount - fee
        next_position = position - quantity
        next_position_cost = max(position_cost - cost_to_sell, 0)
        if next_position == 0:
            next_position_cost = 0

    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO paper_order(
                session_id, symbol, order_date, order_type, side,
                price, quantity, amount, fee, status, remark
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                session_id,
                symbol,
                trade_date,
                "MARKET",
                side,
                round(fill_price, 4),
                quantity,
                round(amount, 2),
                round(fee, 2),
                "FILLED",
                remark,
            ),
        )
        order_id = cursor.lastrowid
        trade_cursor = conn.execute(
            """
            INSERT INTO paper_trade(
                session_id, symbol, trade_date, side, price,
                quantity, amount, fee, pnl
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                session_id,
                symbol,
                trade_date,
                side,
                round(fill_price, 4),
                quantity,
                round(amount, 2),
                round(fee, 2),
                None if pnl is None else round(pnl, 2),
            ),
        )
        trade_id = trade_cursor.lastrowid
        conn.execute(
            """
            UPDATE paper_session
            SET cash = ?, position = ?, position_cost = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (round(next_cash, 2), next_position, round(next_position_cost, 2), session_id),
        )
        conn.commit()

    return {
        "order_id": order_id,
        "trade_id": trade_id,
        "side": side,
        "price": round(fill_price, 4),
        "quantity": quantity,
        "amount": round(amount, 2),
        "fee": round(fee, 2),
        "pnl": None if pnl is None else round(pnl, 2),
        "remark": remark,
    }


def _record_equity(session: dict[str, Any], symbol: str, bar: dict[str, Any]) -> None:
    session = _get_session(symbol)
    close_price = float(bar["close"])
    position = int(session["position"])
    cash = float(session["cash"])
    market_value = position * close_price
    total_equity = cash + market_value

    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO paper_equity(
                session_id, symbol, trade_date, cash, position,
                market_value, total_equity, close_price
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                int(session["id"]),
                symbol,
                bar["date"],
                round(cash, 2),
                position,
                round(market_value, 2),
                round(total_equity, 2),
                close_price,
            ),
        )
        conn.commit()


def _build_state(symbol: str) -> dict[str, Any]:
    symbol = _normalize_symbol(symbol)
    df = _load_market_data(symbol)
    session = _get_session(symbol)
    ma_df = _calc_ma_snapshot(df, int(session["short_window"]), int(session["long_window"]))

    current_index = int(session["current_index"])
    current_row = ma_df.iloc[current_index] if 0 <= current_index < len(ma_df) else None
    current_bar = _to_bar(current_row)
    latest_price = float(current_row["close"]) if current_row is not None else 0

    position = int(session["position"])
    position_cost = float(session["position_cost"])
    market_value = position * latest_price
    total_equity = float(session["cash"]) + market_value
    avg_cost = position_cost / position if position > 0 else 0

    with get_connection() as conn:
        orders = conn.execute(
            """
            SELECT id, order_date, order_type, side, price, quantity, amount, fee, status, remark, created_at
            FROM paper_order
            WHERE session_id = ?
            ORDER BY id DESC
            LIMIT 30
            """,
            (int(session["id"]),),
        ).fetchall()
        trades = conn.execute(
            """
            SELECT id, trade_date, side, price, quantity, amount, fee, pnl, created_at
            FROM paper_trade
            WHERE session_id = ?
            ORDER BY id DESC
            LIMIT 30
            """,
            (int(session["id"]),),
        ).fetchall()
        equity_curve = conn.execute(
            """
            SELECT trade_date as date, cash, position, market_value, total_equity, close_price
            FROM paper_equity
            WHERE session_id = ?
            ORDER BY id ASC
            """,
            (int(session["id"]),),
        ).fetchall()

    return {
        "session": {
            **session,
            "cash": round(float(session["cash"]), 2),
            "position_cost": round(position_cost, 2),
            "progress": round(((current_index + 1) / len(ma_df)) * 100, 2) if len(ma_df) else 0,
            "total_bars": int(len(ma_df)),
            "next_index": current_index + 1,
        },
        "current_bar": current_bar,
        "position": {
            "symbol": symbol,
            "quantity": position,
            "avg_cost": round(avg_cost, 4),
            "latest_price": round(latest_price, 4),
            "market_value": round(market_value, 2),
            "position_cost": round(position_cost, 2),
            "unrealized_pnl": round(market_value - position_cost, 2),
        },
        "account": {
            "initial_cash": round(float(session["initial_cash"]), 2),
            "cash": round(float(session["cash"]), 2),
            "market_value": round(market_value, 2),
            "total_equity": round(total_equity, 2),
            "total_return": round((total_equity - float(session["initial_cash"])) / float(session["initial_cash"]), 6),
        },
        "orders": [dict(row) for row in orders],
        "trades": [dict(row) for row in trades],
        "equity_curve": [dict(row) for row in equity_curve],
    }


def _step_once(symbol: str, auto_strategy: bool) -> dict[str, Any]:
    symbol = _normalize_symbol(symbol)
    df = _load_market_data(symbol)
    session = _get_session(symbol)
    current_index = int(session["current_index"])
    next_index = current_index + 1

    if next_index >= len(df):
        with get_connection() as conn:
            conn.execute(
                """
                UPDATE paper_session
                SET status = 'finished', last_signal = 'END', last_message = '行情已回放结束', updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (int(session["id"]),),
            )
            conn.commit()
        return {"message": "行情已回放结束", "state": _build_state(symbol)}

    ma_df = _calc_ma_snapshot(df, int(session["short_window"]), int(session["long_window"]))
    row = ma_df.iloc[next_index]
    bar = _to_bar(row)
    if bar is None:
        raise HTTPException(status_code=400, detail="无法读取当前行情")

    signal = "HOLD"
    message = "无交易信号"
    filled_order = None

    with get_connection() as conn:
        conn.execute(
            """
            UPDATE paper_session
            SET current_index = ?, status = 'running', updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (next_index, int(session["id"])),
        )
        conn.commit()

    session = _get_session(symbol)

    if auto_strategy and next_index > 0:
        prev = ma_df.iloc[next_index - 1]
        short_ma = row["short_ma"]
        long_ma = row["long_ma"]
        prev_short = prev["short_ma"]
        prev_long = prev["long_ma"]

        has_ma = not any(pd.isna(value) for value in [short_ma, long_ma, prev_short, prev_long])
        if has_ma:
            if prev_short <= prev_long and short_ma > long_ma and int(session["position"]) == 0:
                raw_price = float(row["close"])
                buy_price = raw_price * (1 + float(session["slippage_rate"]))
                quantity = int(float(session["cash"]) / (buy_price * (1 + float(session["fee_rate"]))))
                if quantity > 0:
                    filled_order = _place_filled_order(
                        session=session,
                        symbol=symbol,
                        side="BUY",
                        quantity=quantity,
                        raw_price=raw_price,
                        trade_date=bar["date"],
                        remark="双均线金叉，自动模拟买入",
                    )
                    signal = "BUY"
                    message = "双均线金叉，已自动模拟买入"
            elif prev_short >= prev_long and short_ma < long_ma and int(session["position"]) > 0:
                filled_order = _place_filled_order(
                    session=session,
                    symbol=symbol,
                    side="SELL",
                    quantity=int(session["position"]),
                    raw_price=float(row["close"]),
                    trade_date=bar["date"],
                    remark="双均线死叉，自动模拟卖出",
                )
                signal = "SELL"
                message = "双均线死叉，已自动模拟卖出"

    _record_equity(session, symbol, bar)

    with get_connection() as conn:
        conn.execute(
            """
            UPDATE paper_session
            SET last_signal = ?, last_message = ?, updated_at = CURRENT_TIMESTAMP
            WHERE symbol = ?
            """,
            (signal, message, symbol),
        )
        conn.commit()

    return {
        "message": message,
        "signal": signal,
        "bar": bar,
        "filled_order": filled_order,
        "state": _build_state(symbol),
    }


@router.post("/reset")
def reset_paper_session(payload: PaperResetRequest):
    symbol = _normalize_symbol(payload.symbol)
    _load_market_data(symbol)

    with get_connection() as conn:
        old = conn.execute("SELECT id FROM paper_session WHERE symbol = ?", (symbol,)).fetchone()
        if old:
            old_id = int(old["id"])
            conn.execute("DELETE FROM paper_order WHERE session_id = ?", (old_id,))
            conn.execute("DELETE FROM paper_trade WHERE session_id = ?", (old_id,))
            conn.execute("DELETE FROM paper_equity WHERE session_id = ?", (old_id,))
            conn.execute("DELETE FROM paper_session WHERE id = ?", (old_id,))

        cursor = conn.execute(
            """
            INSERT INTO paper_session(
                symbol, initial_cash, cash, position, position_cost, current_index,
                short_window, long_window, fee_rate, slippage_rate,
                status, last_signal, last_message
            )
            VALUES (?, ?, ?, 0, 0, -1, ?, ?, ?, ?, 'running', 'INIT', '模拟账户已重置')
            """,
            (
                symbol,
                payload.initial_cash,
                payload.initial_cash,
                payload.short_window,
                payload.long_window,
                payload.fee_rate,
                payload.slippage_rate,
            ),
        )
        conn.commit()

    return {
        "message": "模拟账户已重置，不会产生任何真实下单",
        "session_id": cursor.lastrowid,
        "state": _build_state(symbol),
    }


@router.get("/sessions")
def list_paper_sessions():
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, symbol, initial_cash, cash, position, position_cost,
                   current_index, short_window, long_window, fee_rate, slippage_rate,
                   status, last_signal, last_message, created_at, updated_at
            FROM paper_session
            ORDER BY updated_at DESC
            """
        ).fetchall()
    return [dict(row) for row in rows]


@router.get("/state/{symbol}")
def get_paper_state(symbol: str):
    return _build_state(symbol)


@router.post("/step")
def step_paper_session(payload: PaperStepRequest):
    return _step_once(payload.symbol, payload.auto_strategy)


@router.post("/run")
def run_paper_session(payload: PaperRunRequest):
    last_result: dict[str, Any] | None = None
    executed = 0
    for _ in range(payload.steps):
        last_result = _step_once(payload.symbol, payload.auto_strategy)
        executed += 1
        if last_result.get("state", {}).get("session", {}).get("status") == "finished":
            break
    return {
        "message": f"已连续回放 {executed} 根 K 线",
        "executed_steps": executed,
        "last_result": last_result,
    }


@router.post("/order")
def place_manual_order(payload: PaperManualOrderRequest):
    symbol = _normalize_symbol(payload.symbol)
    session = _get_session(symbol)
    df = _load_market_data(symbol)
    current_index = int(session["current_index"])
    if current_index < 0:
        raise HTTPException(status_code=400, detail="请先单步推进行情，产生当前价格后再手动模拟下单")
    if current_index >= len(df):
        raise HTTPException(status_code=400, detail="行情已结束，无法继续下单")

    row = df.iloc[current_index]
    bar = _to_bar(_calc_ma_snapshot(df, int(session["short_window"]), int(session["long_window"])).iloc[current_index])
    if bar is None:
        raise HTTPException(status_code=400, detail="无法读取当前行情")

    filled_order = _place_filled_order(
        session=session,
        symbol=symbol,
        side=payload.side,
        quantity=payload.quantity,
        raw_price=float(row["close"]),
        trade_date=bar["date"],
        remark="用户手动模拟下单",
    )
    _record_equity(session, symbol, bar)

    with get_connection() as conn:
        conn.execute(
            """
            UPDATE paper_session
            SET last_signal = ?, last_message = ?, updated_at = CURRENT_TIMESTAMP
            WHERE symbol = ?
            """,
            (payload.side, "用户手动模拟下单已成交", symbol),
        )
        conn.commit()

    return {
        "message": "手动模拟下单已成交，不会产生任何真实下单",
        "filled_order": filled_order,
        "state": _build_state(symbol),
    }
