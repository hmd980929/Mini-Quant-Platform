from __future__ import annotations

from pydantic import BaseModel, Field, model_validator


class PaperResetRequest(BaseModel):
    symbol: str = Field(..., min_length=1, description="标的代码")
    initial_cash: float = Field(100000, gt=0, description="模拟初始资金")
    short_window: int = Field(5, ge=1, description="短均线周期")
    long_window: int = Field(20, ge=2, description="长均线周期")
    fee_rate: float = Field(0.0003, ge=0, le=0.1, description="手续费率")
    slippage_rate: float = Field(0.0002, ge=0, le=0.1, description="滑点率")

    @model_validator(mode="after")
    def validate_windows(self):
        if self.short_window >= self.long_window:
            raise ValueError("短均线周期必须小于长均线周期")
        return self


class PaperStepRequest(BaseModel):
    symbol: str = Field(..., min_length=1, description="标的代码")
    auto_strategy: bool = Field(True, description="是否启用双均线自动模拟下单")


class PaperRunRequest(BaseModel):
    symbol: str = Field(..., min_length=1, description="标的代码")
    steps: int = Field(20, ge=1, le=500, description="连续回放 K 线数量，最多 500")
    auto_strategy: bool = Field(True, description="是否启用双均线自动模拟下单")


class PaperManualOrderRequest(BaseModel):
    symbol: str = Field(..., min_length=1, description="标的代码")
    side: str = Field(..., description="BUY 或 SELL")
    quantity: int = Field(..., ge=1, description="模拟下单数量")

    @model_validator(mode="after")
    def validate_side(self):
        self.side = self.side.upper().strip()
        if self.side not in {"BUY", "SELL"}:
            raise ValueError("side 只支持 BUY 或 SELL")
        return self
