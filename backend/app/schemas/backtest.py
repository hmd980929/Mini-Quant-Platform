from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field, model_validator


class BacktestRequest(BaseModel):
    symbol: str = Field(..., min_length=1, description="标的代码")
    initial_cash: float = Field(100000, gt=0, description="初始资金")
    short_window: int = Field(5, ge=1, description="短均线周期")
    long_window: int = Field(20, ge=2, description="长均线周期")
    fee_rate: float = Field(0.0003, ge=0, le=0.1, description="手续费率")
    slippage_rate: float = Field(0.0002, ge=0, le=0.1, description="滑点率")
    start_date: Optional[str] = Field(None, description="回测开始日期，格式 YYYY-MM-DD")
    end_date: Optional[str] = Field(None, description="回测结束日期，格式 YYYY-MM-DD")

    @model_validator(mode="after")
    def validate_windows(self):
        if self.short_window >= self.long_window:
            raise ValueError("短均线周期必须小于长均线周期")
        return self
