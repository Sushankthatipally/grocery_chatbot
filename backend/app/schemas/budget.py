from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class BudgetCategoryInput(BaseModel):
    category: str
    limit_amount: float = Field(ge=0)


class MonthlyBudgetUpdate(BaseModel):
    total_budget: float | None = Field(default=None, ge=0)
    category_budgets: list[BudgetCategoryInput] = Field(default_factory=list)
    warning_threshold_percent: float = Field(default=80, ge=0, le=100)
    critical_threshold_percent: float = Field(default=100, ge=0, le=200)
    notes: str | None = None


class BudgetCategoryStatus(BaseModel):
    category: str
    budget: float = Field(ge=0)
    spent: float = Field(ge=0)
    remaining: float
    usage_ratio: float = Field(ge=0)
    status: Literal["healthy", "warning", "exceeded", "unset"]


class BudgetAlert(BaseModel):
    id: str
    scope: Literal["total", "category"]
    category: str | None = None
    severity: Literal["warning", "exceeded"]
    message: str
    current_spend: float = Field(ge=0)
    budget: float = Field(ge=0)
    related_bill_ids: list[str] = Field(default_factory=list)


class MonthlyBudgetResponse(BaseModel):
    month: str
    currency: str = "INR"
    total_budget: float | None = None
    total_spent: float = Field(ge=0)
    total_remaining: float | None = None
    usage_ratio: float | None = None
    status: Literal["not_set", "healthy", "warning", "exceeded"]
    category_budgets: list[BudgetCategoryStatus] = Field(default_factory=list)
    alerts: list[BudgetAlert] = Field(default_factory=list)
    updated_at: datetime | None = None
    notes: str | None = None
