from __future__ import annotations

import json

import pandas as pd
from fastapi import APIRouter, HTTPException

from app.core.backtest_engine import BacktestConfig, SimpleBacktestEngine
from app.db import UPLOAD_DIR, get_connection
from app.schemas.backtest import BacktestRequest

router = APIRouter()


@router.post("/run")
def run_backtest(payload: BacktestRequest):
    symbol = payload.symbol.strip()
    file_path = UPLOAD_DIR / f"{symbol}.csv"
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="未找到该标的的行情文件，请先上传 CSV")

    try:
        df = pd.read_csv(file_path)
        config = BacktestConfig(
            initial_cash=payload.initial_cash,
            fee_rate=payload.fee_rate,
            slippage_rate=payload.slippage_rate,
            short_window=payload.short_window,
            long_window=payload.long_window,
            start_date=payload.start_date,
            end_date=payload.end_date,
        )
        result = SimpleBacktestEngine(df, config).run_ma_strategy()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"回测执行失败：{exc}") from exc

    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO backtest_task(
                symbol, strategy_name, initial_cash, short_window, long_window,
                fee_rate, slippage_rate, start_date, end_date,
                final_equity, total_return, annual_return, max_drawdown,
                win_rate, trade_count, status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                symbol,
                "MA_CROSS",
                payload.initial_cash,
                payload.short_window,
                payload.long_window,
                payload.fee_rate,
                payload.slippage_rate,
                payload.start_date,
                payload.end_date,
                result["final_equity"],
                result["total_return"],
                result["annual_return"],
                result["max_drawdown"],
                result["win_rate"],
                result["trade_count"],
                "success",
            ),
        )
        task_id = cursor.lastrowid

        for trade in result["trades"]:
            conn.execute(
                """
                INSERT INTO backtest_trade(
                    task_id, trade_date, trade_type, price, quantity, amount, fee, pnl
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    task_id,
                    trade["date"],
                    trade["type"],
                    trade["price"],
                    trade["quantity"],
                    trade["amount"],
                    trade["fee"],
                    trade.get("pnl"),
                ),
            )
        conn.commit()

    result["task_id"] = task_id
    result["symbol"] = symbol
    result["strategy_name"] = "MA_CROSS"
    return result


@router.get("/tasks")
def list_backtest_tasks():
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, symbol, strategy_name, initial_cash, short_window, long_window,
                   fee_rate, slippage_rate, start_date, end_date, final_equity,
                   total_return, annual_return, max_drawdown, win_rate, trade_count,
                   status, created_at
            FROM backtest_task
            ORDER BY id DESC
            LIMIT 50
            """
        ).fetchall()
    return [dict(row) for row in rows]


@router.get("/tasks/{task_id}")
def get_backtest_task(task_id: int):
    with get_connection() as conn:
        task = conn.execute(
            """
            SELECT * FROM backtest_task WHERE id = ?
            """,
            (task_id,),
        ).fetchone()
        if not task:
            raise HTTPException(status_code=404, detail="未找到回测任务")

        trades = conn.execute(
            """
            SELECT trade_date as date, trade_type as type, price, quantity, amount, fee, pnl
            FROM backtest_trade
            WHERE task_id = ?
            ORDER BY trade_date ASC, id ASC
            """,
            (task_id,),
        ).fetchall()

    return {
        "task": dict(task),
        "trades": [dict(row) for row in trades],
    }
