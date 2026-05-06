from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Iterator

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
DB_PATH = DATA_DIR / "mini_quant.db"


def ensure_data_dirs() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def get_connection() -> sqlite3.Connection:
    ensure_data_dirs()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def get_db() -> Iterator[sqlite3.Connection]:
    conn = get_connection()
    try:
        yield conn
    finally:
        conn.close()


def init_db() -> None:
    ensure_data_dirs()
    with get_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS market_file (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL UNIQUE,
                filename TEXT NOT NULL,
                row_count INTEGER NOT NULL DEFAULT 0,
                start_date TEXT,
                end_date TEXT,
                source TEXT NOT NULL DEFAULT 'csv',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS realtime_quote_cache (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL UNIQUE,
                name TEXT,
                price REAL,
                change_percent REAL,
                change_amount REAL,
                open_price REAL,
                high_price REAL,
                low_price REAL,
                prev_close REAL,
                volume REAL,
                amount REAL,
                source TEXT NOT NULL DEFAULT 'akshare',
                quote_time TEXT DEFAULT CURRENT_TIMESTAMP,
                raw_json TEXT,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS backtest_task (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL,
                strategy_name TEXT NOT NULL,
                initial_cash REAL NOT NULL,
                short_window INTEGER NOT NULL,
                long_window INTEGER NOT NULL,
                fee_rate REAL NOT NULL,
                slippage_rate REAL NOT NULL,
                start_date TEXT,
                end_date TEXT,
                final_equity REAL,
                total_return REAL,
                annual_return REAL,
                max_drawdown REAL,
                win_rate REAL,
                trade_count INTEGER,
                status TEXT NOT NULL DEFAULT 'success',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS backtest_trade (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id INTEGER NOT NULL,
                trade_date TEXT NOT NULL,
                trade_type TEXT NOT NULL,
                price REAL NOT NULL,
                quantity INTEGER NOT NULL,
                amount REAL NOT NULL,
                fee REAL NOT NULL,
                pnl REAL,
                FOREIGN KEY(task_id) REFERENCES backtest_task(id)
            );

            CREATE TABLE IF NOT EXISTS paper_session (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL UNIQUE,
                data_source TEXT NOT NULL DEFAULT 'local',
                initial_cash REAL NOT NULL,
                cash REAL NOT NULL,
                position INTEGER NOT NULL DEFAULT 0,
                position_cost REAL NOT NULL DEFAULT 0,
                current_index INTEGER NOT NULL DEFAULT -1,
                short_window INTEGER NOT NULL DEFAULT 5,
                long_window INTEGER NOT NULL DEFAULT 20,
                fee_rate REAL NOT NULL DEFAULT 0.0003,
                slippage_rate REAL NOT NULL DEFAULT 0.0002,
                status TEXT NOT NULL DEFAULT 'running',
                last_signal TEXT,
                last_message TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS paper_order (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL,
                symbol TEXT NOT NULL,
                order_date TEXT NOT NULL,
                order_type TEXT NOT NULL,
                side TEXT NOT NULL,
                price REAL NOT NULL,
                quantity INTEGER NOT NULL,
                amount REAL NOT NULL,
                fee REAL NOT NULL,
                status TEXT NOT NULL,
                remark TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(session_id) REFERENCES paper_session(id)
            );

            CREATE TABLE IF NOT EXISTS paper_trade (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL,
                symbol TEXT NOT NULL,
                trade_date TEXT NOT NULL,
                side TEXT NOT NULL,
                price REAL NOT NULL,
                quantity INTEGER NOT NULL,
                amount REAL NOT NULL,
                fee REAL NOT NULL,
                pnl REAL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(session_id) REFERENCES paper_session(id)
            );

            CREATE TABLE IF NOT EXISTS paper_equity (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL,
                symbol TEXT NOT NULL,
                trade_date TEXT NOT NULL,
                cash REAL NOT NULL,
                position INTEGER NOT NULL,
                market_value REAL NOT NULL,
                total_equity REAL NOT NULL,
                close_price REAL NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(session_id) REFERENCES paper_session(id)
            );
            """
        )
        conn.commit()
