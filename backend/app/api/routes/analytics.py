from fastapi import APIRouter, Depends, HTTPException, status
from pymongo.database import Database

from app.api.deps import get_current_user_id
from app.core.database import get_db
from app.schemas.analytics import AnalyticsOverview
from app.services.analytics_service import get_monthly_analytics

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/overview", response_model=AnalyticsOverview)
def read_analytics_overview(
    month: str | None = None,
    user_id: str = Depends(get_current_user_id),
    db: Database = Depends(get_db),
) -> AnalyticsOverview:
    try:
        return get_monthly_analytics(db=db, user_id=user_id, month=month)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Month must use YYYY-MM format.") from exc
