from __future__ import annotations

from hashlib import sha1
import json
import os
import re

from redis.exceptions import RedisError

from app.core.redis import redis_client

CACHE_TTL_SECONDS = int(os.getenv("CHAT_CACHE_TTL_SECONDS", "604800"))


class CacheService:
    def normalize_message(self, message: str) -> str:
        text = re.sub(r"[^\w\s?'-]", " ", message.lower())
        return re.sub(r"\s+", " ", text).strip()

    async def get_cached_answer(self, user_id: str, bill_version: str, message: str) -> str | None:
        key = self._build_key(user_id=user_id, bill_version=bill_version, message=message)
        try:
            payload = await redis_client().get(key)
        except RedisError:
            return None

        if not payload:
            return None
        try:
            data = json.loads(payload)
        except json.JSONDecodeError:
            return None

        answer = data.get("answer")
        return answer if isinstance(answer, str) and answer.strip() else None

    async def set_cached_answer(self, user_id: str, bill_version: str, message: str, answer: str, *, source: str = "gemini") -> None:
        key = self._build_key(user_id=user_id, bill_version=bill_version, message=message)
        try:
            await redis_client().set(
                key,
                json.dumps({"answer": answer, "source": source}, ensure_ascii=True),
                ex=CACHE_TTL_SECONDS,
            )
        except RedisError:
            return

    def _build_key(self, user_id: str, bill_version: str, message: str) -> str:
        normalized_message = self.normalize_message(message)
        message_hash = sha1(normalized_message.encode("utf-8")).hexdigest()
        return f"chat-answer:v1:{user_id}:{bill_version}:{message_hash}"


cache_service = CacheService()
