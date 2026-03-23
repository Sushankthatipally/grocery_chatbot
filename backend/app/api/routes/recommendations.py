from fastapi import APIRouter, Depends, HTTPException, status
from pymongo.database import Database

from app.api.deps import get_current_user_id
from app.core.database import get_db
from app.schemas.recommendation import RecommendationResponse
from app.services.recommendation_service import get_recommendations

router = APIRouter(prefix="/recommendations", tags=["recommendations"])


@router.get("", response_model=RecommendationResponse)
def read_recommendations(
    month: str | None = None,
    limit: int = 10,
    user_id: str = Depends(get_current_user_id),
    db: Database = Depends(get_db),
) -> RecommendationResponse:
    try:
        return get_recommendations(db=db, user_id=user_id, month=month, limit=limit)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Month must use YYYY-MM format.") from exc
