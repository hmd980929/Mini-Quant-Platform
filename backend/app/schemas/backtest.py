from __future__ import annotations

from pydantic import BaseModel, Field, model_validator


class BacktestRequest(BaseModel):
    symbol: str = Field(..., min_length=1)
    initial_cash: float = Field(100000, gt=0)
    short_window: int = Field(5, ge=1)
    long_window: int = Field(20, ge=2)
    fee_rate: float = Field(0.0003, ge=0, le=0.1)
    slippage_rate: float = Field(0.0002, ge=0, le=0.1)
    start_date: str | None = None
    end_date: str | None = None

    @model_validator(mode="after")
    def validate_windows(self):
        if self.short_window >= self.long_window:
            raise ValueError("短均线周期必须小于长均线周期")
        return self
