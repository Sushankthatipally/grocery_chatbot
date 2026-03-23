from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any

from pymongo.database import Database

from app.models.bill import BillStatus
from app.models.chat import ChatRole
from app.services.cache_service import cache_service
from app.services.gemini_service import GeminiServiceError, gemini_service

CHAT_MESSAGES_COLLECTION = "chat_messages"
RECEIPTS_COLLECTION = "receipts"


async def answer_bill_question(
    db: Database,
    user_id: str,
    message: str,
    channel: str = "web",
    external_chat_id: str | None = None,
) -> str:
    normalized_message = cache_service.normalize_message(message)
    bill_version = _compute_bill_version(db=db, user_id=user_id)
    cached_answer = await cache_service.get_cached_answer(
        user_id=user_id,
        bill_version=bill_version,
        message=normalized_message,
    )
    if cached_answer:
        _store_chat_exchange(
            db=db,
            user_id=user_id,
            message=message,
            answer=cached_answer,
            channel=channel,
            external_chat_id=external_chat_id,
            question_key=normalized_message,
            bill_version=bill_version,
            source="redis",
        )
        return cached_answer

    previous_answer = _find_previous_answer(
        db=db,
        user_id=user_id,
        question_key=normalized_message,
        bill_version=bill_version,
    )
    if previous_answer:
        await cache_service.set_cached_answer(
            user_id=user_id,
            bill_version=bill_version,
            message=normalized_message,
            answer=previous_answer,
            source="chatdb",
        )
        _store_chat_exchange(
            db=db,
            user_id=user_id,
            message=message,
            answer=previous_answer,
            channel=channel,
            external_chat_id=external_chat_id,
            question_key=normalized_message,
            bill_version=bill_version,
            source="chatdb",
        )
        return previous_answer

    receipts = list(
        db[RECEIPTS_COLLECTION]
        .find({"user_id": user_id})
        .sort("uploaded_at", -1)
        .limit(12)
    )

    if not receipts:
        answer = "No bills are stored yet. Upload a receipt first and I can summarize it."
        _store_chat_exchange(
            db=db,
            user_id=user_id,
            message=message,
            answer=answer,
            channel=channel,
            external_chat_id=external_chat_id,
            question_key=normalized_message,
            bill_version=bill_version,
            source="empty",
        )
        return answer

    purchase_history = [_serialize_receipt_for_chat(document) for document in receipts]

    try:
        answer = await gemini_service.answer_from_purchase_history(
            user_message=message,
            purchase_history=purchase_history,
        )
        source = "gemini"
    except GeminiServiceError:
        answer = _fallback_answer_from_history(message=message, purchase_history=purchase_history)
        source = "fallback"

    await cache_service.set_cached_answer(
        user_id=user_id,
        bill_version=bill_version,
        message=normalized_message,
        answer=answer,
        source=source,
    )
    _store_chat_exchange(
        db=db,
        user_id=user_id,
        message=message,
        answer=answer,
        channel=channel,
        external_chat_id=external_chat_id,
        question_key=normalized_message,
        bill_version=bill_version,
        source=source,
    )
    return answer


def _store_chat_exchange(
    db: Database,
    user_id: str,
    message: str,
    answer: str,
    channel: str,
    external_chat_id: str | None,
    question_key: str,
    bill_version: str,
    source: str,
) -> None:
    now = datetime.utcnow()
    db[CHAT_MESSAGES_COLLECTION].insert_many(
        [
            {
                "user_id": user_id,
                "role": ChatRole.USER.value,
                "content": message,
                "created_at": now,
                "channel": channel,
                "external_chat_id": external_chat_id,
                "question_key": question_key,
                "bill_version": bill_version,
                "source": source,
            },
            {
                "user_id": user_id,
                "role": ChatRole.ASSISTANT.value,
                "content": answer,
                "created_at": now,
                "channel": channel,
                "external_chat_id": external_chat_id,
                "question_key": question_key,
                "bill_version": bill_version,
                "source": source,
            },
        ]
    )


def _find_previous_answer(db: Database, user_id: str, question_key: str, bill_version: str) -> str | None:
    document = db[CHAT_MESSAGES_COLLECTION].find_one(
        {
            "user_id": user_id,
            "role": ChatRole.ASSISTANT.value,
            "question_key": question_key,
            "bill_version": bill_version,
        },
        sort=[("created_at", -1)],
    )
    if not document:
        return None
    content = document.get("content")
    return content if isinstance(content, str) and content.strip() else None


def _compute_bill_version(db: Database, user_id: str) -> str:
    receipt_count = db[RECEIPTS_COLLECTION].count_documents({"user_id": user_id, "status": BillStatus.DONE.value})
    latest_receipt = db[RECEIPTS_COLLECTION].find_one(
        {"user_id": user_id, "status": BillStatus.DONE.value},
        sort=[("processed_at", -1), ("uploaded_at", -1)],
    )
    latest_marker = None
    if latest_receipt:
        latest_marker = latest_receipt.get("processed_at") or latest_receipt.get("uploaded_at")
    if isinstance(latest_marker, datetime):
        stamp = latest_marker.isoformat()
    else:
        stamp = "none"
    return f"{receipt_count}:{stamp}"


def _serialize_receipt_for_chat(document: dict) -> dict:
    raw_payload = document.get("gemini_payload")
    if isinstance(raw_payload, dict):
        payload = dict(raw_payload)
        payload.setdefault("currency", document.get("currency", "INR"))
        payload["uploaded_at"] = document.get("uploaded_at")
        return payload

    return {
        "store_name": document.get("store_name"),
        "bill_date": document.get("bill_date"),
        "total_amount": document.get("total_amount"),
        "currency": document.get("currency", "INR"),
        "uploaded_at": document.get("uploaded_at"),
        "items": [
            {
                "hsn": item.get("hsn"),
                "product_name": _first_present(item.get("product_name"), item.get("name")),
                "qty": _first_present(item.get("qty"), item.get("quantity")),
                "rate": _first_present(item.get("rate"), item.get("unit_price")),
                "total_value": _first_present(item.get("total_value"), item.get("total_price")),
            }
            for item in (document.get("items") or [])
        ],
    }


def _first_present(*values):
    for value in values:
        if value is not None:
            return value
    return None


def _fallback_answer_from_history(message: str, purchase_history: list[dict]) -> str:
    normalized = message.lower().strip()

    if any(keyword in normalized for keyword in ("total", "spend", "spent", "summary")):
        total = sum(
            Decimal(str(receipt.get("total_amount") or 0))
            for receipt in purchase_history
        )
        return f"You have {len(purchase_history)} stored bills with a combined total of INR {total:.2f}."

    if any(keyword in normalized for keyword in ("recent", "latest", "last")):
        latest = purchase_history[0]
        return (
            f"Your latest bill is from {latest.get('store_name') or 'Unknown Store'} on "
            f"{latest.get('bill_date') or 'unknown date'} for INR "
            f"{Decimal(str(latest.get('total_amount') or 0)):.2f}."
        )

    flattened_items = [
        item.get("product_name")
        for receipt in purchase_history
        for item in receipt.get("items", [])
        if item.get("product_name")
    ]
    if flattened_items:
        preview = ", ".join(flattened_items[:5])
        return f"I found these items in your purchase history: {preview}."

    return "I don't have a record of that."
