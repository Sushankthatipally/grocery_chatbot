from fastapi import APIRouter, Depends, HTTPException, status
from pymongo.database import Database

from app.api.deps import get_current_user_id
from app.core.database import get_db
from app.schemas.budget import BudgetAlert, MonthlyBudgetResponse, MonthlyBudgetUpdate
from app.services.budget_service import dismiss_budget_alert, get_monthly_budget_view, list_budget_alerts, upsert_monthly_budget

router = APIRouter(prefix="/budgets", tags=["budgets"])


@router.get("", response_model=MonthlyBudgetResponse)
def read_current_budget(
    month: str | None = None,
    user_id: str = Depends(get_current_user_id),
    db: Database = Depends(get_db),
) -> MonthlyBudgetResponse:
    try:
        return get_monthly_budget_view(db=db, user_id=user_id, month=month)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Month must use YYYY-MM format.") from exc


@router.put("/{month}", response_model=MonthlyBudgetResponse)
def update_monthly_budget(
    month: str,
    payload: MonthlyBudgetUpdate,
    user_id: str = Depends(get_current_user_id),
    db: Database = Depends(get_db),
) -> MonthlyBudgetResponse:
    try:
        return upsert_monthly_budget(db=db, user_id=user_id, month=month, payload=payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Month must use YYYY-MM format.") from exc


@router.get("/{month}/alerts", response_model=list[BudgetAlert])
def read_budget_alerts(
    month: str,
    user_id: str = Depends(get_current_user_id),
    db: Database = Depends(get_db),
) -> list[BudgetAlert]:
    try:
        return list_budget_alerts(db=db, user_id=user_id, month=month)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Month must use YYYY-MM format.") from exc


@router.patch("/{month}/alerts/{alert_id}/dismiss", response_model=BudgetAlert)
def dismiss_alert(
    month: str,
    alert_id: str,
    user_id: str = Depends(get_current_user_id),
    db: Database = Depends(get_db),
) -> BudgetAlert:
    try:
        return dismiss_budget_alert(db=db, user_id=user_id, month=month, alert_id=alert_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
