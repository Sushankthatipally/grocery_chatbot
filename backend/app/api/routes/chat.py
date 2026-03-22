from fastapi import APIRouter, Depends
from pymongo.database import Database

from app.api.deps import get_current_user_id
from app.core.database import get_db
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.chat_service import answer_bill_question

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
async def chat_about_bills(
    payload: ChatRequest,
    user_id: str = Depends(get_current_user_id),
    db: Database = Depends(get_db),
) -> ChatResponse:
    answer = await answer_bill_question(db=db, user_id=user_id, message=payload.message)
    return ChatResponse(answer=answer)
