from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.models.bill import BillStatus


class BillItemRead(BaseModel):
    id: str
    hsn: str | None = None
    product_name: str | None = None
    qty: Decimal | None = None
    rate: Decimal | None = None
    total_value: Decimal | None = None
    name: str
    quantity: Decimal | None = None
    unit_price: Decimal | None = None
    total_price: Decimal | None = None
    category: str | None = None
    confidence_score: Decimal | None = None


class BillSummary(BaseModel):
    id: str
    source_file_name: str | None = None
    store_name: str | None = None
    bill_date: date | None = None
    uploaded_at: datetime
    status: BillStatus
    total_amount: Decimal | None = None
    currency: str = "INR"


class BillDetail(BillSummary):
    raw_text: str | None = None
    image_url: str | None = None
    processed_at: datetime | None = None
    items: list[BillItemRead] = Field(default_factory=list)
    gemini_payload: dict | list | None = None
    analysis_provider: str | None = None


class UploadBillResponse(BaseModel):
    message: str
    bill: BillDetail
