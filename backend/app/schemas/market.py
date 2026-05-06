from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field, model_validator


class HistoryDownloadRequest(BaseModel):
    symbol: str = Field(..., min_length=1, description="股票代码，例如 000001")
    start_date: str = Field(..., description="开始日期，YYYY-MM-DD")
    end_date: str = Field(..., description="结束日期，YYYY-MM-DD")
    adjust: str = Field("qfq", description="复权类型：空字符串/qfq/hfq")

    @model_validator(mode="after")
    def validate_dates(self):
        try:
            start = date.fromisoformat(self.start_date)
            end = date.fromisoformat(self.end_date)
        except ValueError as exc:
            raise ValueError("日期格式必须为 YYYY-MM-DD") from exc
        if start > end:
            raise ValueError("开始日期不能晚于结束日期")
        self.adjust = self.adjust.strip()
        if self.adjust not in {"", "qfq", "hfq"}:
            raise ValueError("adjust 只支持空字符串、qfq、hfq")
        return self
