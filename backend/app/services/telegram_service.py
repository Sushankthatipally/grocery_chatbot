from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Any

import httpx
from pymongo.database import Database

from app.core.config import settings
from app.core.database import get_database
from app.services.chat_service import answer_bill_question

TELEGRAM_API_BASE = "https://api.telegram.org"
TELEGRAM_LINKS_COLLECTION = "telegram_links"


class TelegramServiceError(RuntimeError):
    pass


class TelegramService:
    def __init__(self) -> None:
        self._task: asyncio.Task | None = None
        self._stop_event = asyncio.Event()
        self._offset = 0

    async def start_polling(self) -> None:
        if not settings.telegram_bot_token.strip():
            return
        if settings.telegram_bot_mode != "polling":
            return
        if self._task and not self._task.done():
            return
        self._stop_event.clear()
        self._task = asyncio.create_task(self._poll_updates())

    async def stop_polling(self) -> None:
        self._stop_event.set()
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None

    async def handle_update(self, db: Database, update: dict[str, Any]) -> dict[str, Any]:
        message = update.get("message") or update.get("edited_message") or update.get("channel_post")
        if not isinstance(message, dict):
            return {"ok": True, "reply": None}

        text = str(message.get("text") or "").strip()
        chat = message.get("chat") or {}
        chat_id = chat.get("id")
        if not text or chat_id is None:
            return {"ok": True, "reply": None}

        if text.startswith("/start"):
            reply = (
                "Ask me about your grocery spending, budgets, or cheapest stores. "
                "Use /link <user_id> if you want this Telegram chat to use a specific account."
            )
            await self.send_message(chat_id=int(chat_id), text=reply)
            return {"ok": True, "reply": reply}

        if text.startswith("/help"):
            reply = (
                "Try asking: What did I spend this month? Which store is cheapest for rice? "
                "Use /link <user_id> to change the linked account."
            )
            await self.send_message(chat_id=int(chat_id), text=reply)
            return {"ok": True, "reply": reply}

        if text.startswith("/link "):
            requested_user_id = text.split(" ", 1)[1].strip()
            if not requested_user_id:
                reply = "Usage: /link <user_id>"
            else:
                self._link_chat(database=db, chat_id=chat_id, user_id=requested_user_id)
                reply = f"This Telegram chat is now linked to {requested_user_id}."
            await self.send_message(chat_id=int(chat_id), text=reply)
            return {"ok": True, "reply": reply}

        user_id = self._resolve_user_id(database=db, chat_id=chat_id)
        reply = await answer_bill_question(
            db=db,
            user_id=user_id,
            message=text,
            channel="telegram",
            external_chat_id=str(chat_id),
        )
        await self.send_message(chat_id=int(chat_id), text=reply)
        return {"ok": True, "reply": reply}

    async def send_message(self, chat_id: int, text: str) -> None:
        token = settings.telegram_bot_token.strip()
        if not token:
            raise TelegramServiceError("TELEGRAM_BOT_TOKEN is not configured.")

        url = f"{TELEGRAM_API_BASE}/bot{token}/sendMessage"
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(url, json={"chat_id": chat_id, "text": text})

        if response.status_code >= 400:
            raise TelegramServiceError(f"Telegram sendMessage failed: {response.text}")

    async def _poll_updates(self) -> None:
        while not self._stop_event.is_set():
            try:
                updates = await self._get_updates()
                database = get_database()
                for update in updates:
                    update_id = update.get("update_id")
                    if isinstance(update_id, int):
                        self._offset = max(self._offset, update_id + 1)
                    await self.handle_update(db=database, update=update)
            except asyncio.CancelledError:
                raise
            except Exception:
                await asyncio.sleep(settings.telegram_poll_interval_seconds)

    async def _get_updates(self) -> list[dict[str, Any]]:
        token = settings.telegram_bot_token.strip()
        if not token:
            return []
        url = f"{TELEGRAM_API_BASE}/bot{token}/getUpdates"
        payload = {
            "offset": self._offset,
            "timeout": 25,
            "allowed_updates": ["message", "edited_message", "channel_post"],
        }
        async with httpx.AsyncClient(timeout=35) as client:
            response = await client.post(url, json=payload)
        if response.status_code >= 400:
            raise TelegramServiceError(f"Telegram getUpdates failed: {response.text}")
        data = response.json()
        result = data.get("result")
        return result if isinstance(result, list) else []

    def _resolve_user_id(self, database: Database, chat_id: int | str) -> str:
        document = database[TELEGRAM_LINKS_COLLECTION].find_one({"telegram_chat_id": str(chat_id)})
        if document and document.get("user_id"):
            return str(document["user_id"])
        return settings.telegram_default_user_id or settings.demo_user_id

    def _link_chat(self, database: Database, chat_id: int | str, user_id: str) -> None:
        database[TELEGRAM_LINKS_COLLECTION].update_one(
            {"telegram_chat_id": str(chat_id)},
            {
                "$set": {
                    "telegram_chat_id": str(chat_id),
                    "user_id": user_id,
                    "linked_at": datetime.utcnow(),
                }
            },
            upsert=True,
        )


telegram_service = TelegramService()
