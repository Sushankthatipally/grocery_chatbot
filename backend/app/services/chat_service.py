from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pymongo.database import Database

from app.models.chat import ChatRole
from app.services.gemini_service import GeminiServiceError, gemini_service

CHAT_MESSAGES_COLLECTION = "chat_messages"
RECEIPTS_COLLECTION = "receipts"


async def answer_bill_question(db: Database, user_id: str, message: str) -> str:
    receipts = list(
        db[RECEIPTS_COLLECTION]
        .find({"user_id": user_id})
        .sort("uploaded_at", -1)
        .limit(5)
    )

    if not receipts:
        answer = "No bills are stored yet. Upload a receipt first and I can summarize it."
        _store_chat_exchange(db=db, user_id=user_id, message=message, answer=answer)
        return answer

    purchase_history = [_serialize_receipt_for_chat(document) for document in receipts]

    try:
        answer = await gemini_service.answer_from_purchase_history(
            user_message=message,
            purchase_history=purchase_history,
        )
    except GeminiServiceError:
        answer = _fallback_answer_from_history(message=message, purchase_history=purchase_history)

    _store_chat_exchange(db=db, user_id=user_id, message=message, answer=answer)
    return answer


def _store_chat_exchange(db: Database, user_id: str, message: str, answer: str) -> None:
    now = datetime.utcnow()
    db[CHAT_MESSAGES_COLLECTION].insert_many(
        [
            {
                "user_id": user_id,
                "role": ChatRole.USER.value,
                "content": message,
                "created_at": now,
            },
            {
                "user_id": user_id,
                "role": ChatRole.ASSISTANT.value,
                "content": answer,
                "created_at": now,
            },
        ]
    )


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
