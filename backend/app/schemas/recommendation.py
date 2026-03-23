from datetime import datetime

from pydantic import BaseModel, Field


class RecommendationItem(BaseModel):
    item_name: str
    normalized_name: str
    suggested_quantity: float = Field(ge=0)
    recommended_store: str
    best_unit_price: float = Field(ge=0)
    estimated_total_price: float = Field(ge=0)
    recent_average_price: float | None = None
    estimated_savings: float = Field(ge=0)
    confidence: float = Field(ge=0, le=1)
    purchase_count: int = Field(ge=0)
    supporting_store_count: int = Field(ge=0)
    last_seen: str | None = None
    reason: str


class RecommendationResponse(BaseModel):
    month: str | None = None
    currency: str = "INR"
    generated_at: datetime
    summary: str
    items: list[RecommendationItem] = Field(default_factory=list)
