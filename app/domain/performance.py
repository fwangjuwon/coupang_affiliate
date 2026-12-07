from datetime import date

from pydantic import BaseModel, Field, model_validator


class PerformancePeriod(BaseModel):
    start: date
    end: date

    @model_validator(mode="after")
    def validate_period(self):
        if self.end < self.start:
            raise ValueError("end date must be greater than or equal to start date")
        return self


class PerformanceSummary(BaseModel):
    period: PerformancePeriod
    clicks: int = Field(ge=0)
    orders: int = Field(ge=0)
    revenue: int = Field(ge=0)
    commission: int = Field(ge=0)

    @property
    def conversion_rate(self) -> float:
        if self.clicks == 0:
            return 0.0
        return self.orders / self.clicks

