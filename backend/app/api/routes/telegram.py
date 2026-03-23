from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pymongo.database import Database

from app.core.config import settings
from app.core.database import get_db
from app.schemas.telegram import TelegramWebhookResponse
from app.services.telegram_service import TelegramServiceError, telegram_service

router = APIRouter(prefix="/telegram", tags=["telegram"])


@router.get("/status")
def read_telegram_status() -> dict[str, str | bool]:
    return {
        "enabled": bool(settings.telegram_bot_token.strip()),
        "mode": settings.telegram_bot_mode,
    }


@router.post("/webhook", response_model=TelegramWebhookResponse)
async def telegram_webhook(
    payload: dict[str, Any],
    db: Database = Depends(get_db),
) -> TelegramWebhookResponse:
    try:
        if settings.telegram_bot_mode == "webhook" and not settings.telegram_webhook_secret.strip():
            raise TelegramServiceError("TELEGRAM_WEBHOOK_SECRET must be configured for webhook mode.")
        await telegram_service.handle_update(db=db, update=payload)
        return TelegramWebhookResponse(ok=True)
    except TelegramServiceError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
