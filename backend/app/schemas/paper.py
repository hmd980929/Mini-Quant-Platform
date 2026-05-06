from __future__ import annotations

from pydantic import BaseModel, Field, model_validator


class PaperResetRequest(BaseModel):
    symbol: str = Field(..., min_length=1)
    data_source: str = Field("local", description="local 或 akshare_history")
    initial_cash: float = Field(100000, gt=0)
    short_window: int = Field(5, ge=1)
    long_window: int = Field(20, ge=2)
    fee_rate: float = Field(0.0003, ge=0, le=0.1)
    slippage_rate: float = Field(0.0002, ge=0, le=0.1)

    @model_validator(mode="after")
    def validate_payload(self):
        if self.short_window >= self.long_window:
            raise ValueError("短均线周期必须小于长均线周期")
        if self.data_source not in {"local", "akshare_history"}:
            raise ValueError("data_source 只支持 local 或 akshare_history")
        return self


class PaperStepRequest(BaseModel):
    symbol: str = Field(..., min_length=1)
    auto_strategy: bool = True


class PaperRunRequest(BaseModel):
    symbol: str = Field(..., min_length=1)
    steps: int = Field(20, ge=1, le=500)
    auto_strategy: bool = True


class PaperManualOrderRequest(BaseModel):
    symbol: str = Field(..., min_length=1)
    side: str = Field(...)
    quantity: int = Field(..., ge=1)

    @model_validator(mode="after")
    def validate_side(self):
        self.side = self.side.upper().strip()
        if self.side not in {"BUY", "SELL"}:
            raise ValueError("side 只支持 BUY 或 SELL")
        return self
