from datetime import date, datetime

from pydantic import BaseModel, Field

from app.schemas.bill import BillSummary


class AnalyticsTrendPoint(BaseModel):
    date: date
    spend: float = Field(ge=0)
    bill_count: int = Field(ge=0)


class AnalyticsBreakdownPoint(BaseModel):
    name: str
    amount: float = Field(ge=0)
    share: float = Field(ge=0)
    count: int = Field(ge=0)


class AnalyticsTopItem(BaseModel):
    name: str
    normalized_name: str
    amount: float = Field(ge=0)
    quantity: float = Field(ge=0)
    store_name: str
    category: str | None = None


class AnalyticsOverview(BaseModel):
    month: str
    generated_at: datetime
    total_spend: float = Field(ge=0)
    bill_count: int = Field(ge=0)
    average_bill: float = Field(ge=0)
    largest_bill: BillSummary | None = None
    recent_bills: list[BillSummary] = Field(default_factory=list)
    trend: list[AnalyticsTrendPoint] = Field(default_factory=list)
    category_breakdown: list[AnalyticsBreakdownPoint] = Field(default_factory=list)
    store_breakdown: list[AnalyticsBreakdownPoint] = Field(default_factory=list)
    top_items: list[AnalyticsTopItem] = Field(default_factory=list)
