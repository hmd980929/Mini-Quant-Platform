from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

import pandas as pd


@dataclass
class BacktestConfig:
    initial_cash: float = 100000
    fee_rate: float = 0.0003
    slippage_rate: float = 0.0002
    short_window: int = 5
    long_window: int = 20
    start_date: Optional[str] = None
    end_date: Optional[str] = None


class SimpleBacktestEngine:
    """简单双均线回测引擎。

    当前版本定位为学习版：
    - 单标的
    - 全仓买入 / 全仓卖出
    - 不接真实交易接口
    - 手续费和滑点用固定比例模拟
    """

    def __init__(self, data: pd.DataFrame, config: BacktestConfig):
        self.raw_data = data.copy()
        self.config = config
        self.initial_cash = float(config.initial_cash)
        self.cash = float(config.initial_cash)
        self.position = 0
        self.position_cost = 0.0
        self.trades: list[dict[str, Any]] = []
        self.equity_curve: list[dict[str, Any]] = []
        self.chart_data: list[dict[str, Any]] = []

    def run_ma_strategy(self) -> dict[str, Any]:
        data = self._prepare_data(self.raw_data)
        if data.empty:
            raise ValueError("回测区间内没有可用行情数据")

        data["short_ma"] = data["close"].rolling(self.config.short_window).mean()
        data["long_ma"] = data["close"].rolling(self.config.long_window).mean()

        prev_short = None
        prev_long = None

        for _, row in data.iterrows():
            date = row["date"]
            close_price = float(row["close"])
            short_ma = row["short_ma"]
            long_ma = row["long_ma"]

            if pd.isna(short_ma) or pd.isna(long_ma):
                self._record_daily_state(row)
                prev_short = short_ma
                prev_long = long_ma
                continue

            # 金叉买入：短均线从下方向上穿过长均线
            buy_signal = (
                prev_short is not None
                and prev_long is not None
                and not pd.isna(prev_short)
                and not pd.isna(prev_long)
                and prev_short <= prev_long
                and short_ma > long_ma
                and self.position == 0
            )

            # 死叉卖出：短均线从上方向下穿过长均线
            sell_signal = (
                prev_short is not None
                and prev_long is not None
                and not pd.isna(prev_short)
                and not pd.isna(prev_long)
                and prev_short >= prev_long
                and short_ma < long_ma
                and self.position > 0
            )

            if buy_signal:
                self._buy(date=date, price=close_price)
            elif sell_signal:
                self._sell(date=date, price=close_price)

            self._record_daily_state(row)
            prev_short = short_ma
            prev_long = long_ma

        return self._build_result(data)

    def _prepare_data(self, data: pd.DataFrame) -> pd.DataFrame:
        required_columns = {"date", "open", "high", "low", "close", "volume"}
        missing_columns = required_columns - set(data.columns)
        if missing_columns:
            raise ValueError(f"CSV 缺少必要字段：{', '.join(sorted(missing_columns))}")

        cleaned = data.copy()
        cleaned["date"] = pd.to_datetime(cleaned["date"]).dt.strftime("%Y-%m-%d")
        for column in ["open", "high", "low", "close", "volume"]:
            cleaned[column] = pd.to_numeric(cleaned[column], errors="coerce")

        cleaned = cleaned.dropna(subset=["date", "open", "high", "low", "close", "volume"])
        cleaned = cleaned.sort_values("date").reset_index(drop=True)

        if self.config.start_date:
            cleaned = cleaned[cleaned["date"] >= self.config.start_date]
        if self.config.end_date:
            cleaned = cleaned[cleaned["date"] <= self.config.end_date]

        return cleaned.reset_index(drop=True)

    def _buy(self, date: str, price: float) -> None:
        buy_price = price * (1 + self.config.slippage_rate)
        quantity = int(self.cash / (buy_price * (1 + self.config.fee_rate)))
        if quantity <= 0:
            return

        amount = quantity * buy_price
        fee = amount * self.config.fee_rate
        total_cost = amount + fee
        if total_cost > self.cash:
            return

        self.cash -= total_cost
        self.position = quantity
        self.position_cost = total_cost

        self.trades.append(
            {
                "date": date,
                "type": "BUY",
                "price": round(buy_price, 4),
                "quantity": quantity,
                "amount": round(amount, 2),
                "fee": round(fee, 2),
                "pnl": None,
            }
        )

    def _sell(self, date: str, price: float) -> None:
        if self.position <= 0:
            return

        sell_price = price * (1 - self.config.slippage_rate)
        quantity = self.position
        amount = quantity * sell_price
        fee = amount * self.config.fee_rate
        pnl = amount - fee - self.position_cost

        self.cash += amount - fee
        self.position = 0
        self.position_cost = 0.0

        self.trades.append(
            {
                "date": date,
                "type": "SELL",
                "price": round(sell_price, 4),
                "quantity": quantity,
                "amount": round(amount, 2),
                "fee": round(fee, 2),
                "pnl": round(pnl, 2),
            }
        )

    def _record_daily_state(self, row: pd.Series) -> None:
        date = row["date"]
        close_price = float(row["close"])
        market_value = self.position * close_price
        total_equity = self.cash + market_value

        self.equity_curve.append(
            {
                "date": date,
                "cash": round(self.cash, 2),
                "position": int(self.position),
                "market_value": round(market_value, 2),
                "total_equity": round(total_equity, 2),
            }
        )

        self.chart_data.append(
            {
                "date": date,
                "open": round(float(row["open"]), 4),
                "high": round(float(row["high"]), 4),
                "low": round(float(row["low"]), 4),
                "close": round(close_price, 4),
                "short_ma": None if pd.isna(row.get("short_ma")) else round(float(row["short_ma"]), 4),
                "long_ma": None if pd.isna(row.get("long_ma")) else round(float(row["long_ma"]), 4),
            }
        )

    def _build_result(self, data: pd.DataFrame) -> dict[str, Any]:
        equity_df = pd.DataFrame(self.equity_curve)
        if equity_df.empty:
            raise ValueError("资金曲线为空，无法生成回测结果")

        final_equity = float(equity_df.iloc[-1]["total_equity"])
        total_return = (final_equity - self.initial_cash) / self.initial_cash

        equity_df["max_equity"] = equity_df["total_equity"].cummax()
        equity_df["drawdown"] = (equity_df["total_equity"] - equity_df["max_equity"]) / equity_df["max_equity"]
        max_drawdown = float(equity_df["drawdown"].min())

        day_count = max(len(equity_df), 1)
        annual_return = (final_equity / self.initial_cash) ** (252 / day_count) - 1

        sell_trades = [trade for trade in self.trades if trade["type"] == "SELL"]
        win_count = len([trade for trade in sell_trades if (trade.get("pnl") or 0) > 0])
        win_rate = win_count / len(sell_trades) if sell_trades else 0

        return {
            "initial_cash": round(self.initial_cash, 2),
            "final_equity": round(final_equity, 2),
            "total_return": round(total_return, 6),
            "annual_return": round(annual_return, 6),
            "max_drawdown": round(max_drawdown, 6),
            "win_rate": round(win_rate, 6),
            "trade_count": len(self.trades),
            "start_date": str(data.iloc[0]["date"]),
            "end_date": str(data.iloc[-1]["date"]),
            "trades": self.trades,
            "equity_curve": self.equity_curve,
            "chart_data": self.chart_data,
        }
