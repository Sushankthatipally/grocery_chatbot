from __future__ import annotations

from datetime import datetime
from decimal import Decimal
import mimetypes
import re
from uuid import uuid4

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import UploadFile
from pymongo.database import Database

from app.models.bill import BillStatus
from app.services.gemini_service import GeminiServiceError, gemini_service
from app.services.ocr import OCRProcessingError, ocr_service
from app.services.parser import categorize_item_name
from app.services.storage import storage_service

RECEIPTS_COLLECTION = "receipts"


def list_bills(db: Database, user_id: str) -> list[dict]:
    cursor = db[RECEIPTS_COLLECTION].find({"user_id": user_id}).sort("uploaded_at", -1)
    return [_serialize_bill_summary(document) for document in cursor]


def get_bill_by_id(db: Database, user_id: str, bill_id: str) -> dict | None:
    object_id = _coerce_object_id(bill_id)
    if object_id is None:
        return None

    document = db[RECEIPTS_COLLECTION].find_one({"_id": object_id, "user_id": user_id})
    if not document:
        return None
    return _serialize_bill_detail(document)


async def create_uploaded_bill(db: Database, user_id: str, upload: UploadFile) -> dict:
    stored_file = await storage_service.save(upload)
    now = datetime.utcnow()

    initial_document = {
        "user_id": user_id,
        "source_file_name": upload.filename,
        "image_url": stored_file.public_url,
        "uploaded_at": now,
        "processed_at": None,
        "status": BillStatus.PENDING.value,
        "raw_text": None,
        "store_name": None,
        "bill_date": None,
        "month_key": None,
        "total_amount": None,
        "currency": "INR",
        "items": [],
        "gemini_payload": None,
        "analysis_provider": None,
    }
    insert_result = db[RECEIPTS_COLLECTION].insert_one(initial_document)
    receipt_id = insert_result.inserted_id

    try:
        db[RECEIPTS_COLLECTION].update_one(
            {"_id": receipt_id},
            {"$set": {"status": BillStatus.PROCESSING.value}},
        )

        raw_text: str | None = None
        try:
            raw_text = await ocr_service.extract_text(
                stored_path=stored_file.stored_path,
                source_file_name=upload.filename,
            )
        except OCRProcessingError:
            raw_text = None

        mime_type = upload.content_type or mimetypes.guess_type(upload.filename or "")[0] or "application/octet-stream"
        gemini_analysis = await gemini_service.analyze_receipt(
            file_path=stored_file.stored_path,
            mime_type=mime_type,
            ocr_text=raw_text,
        )

        normalized_items = _normalize_gemini_items(gemini_analysis.items)
        month_key = gemini_analysis.bill_date[:7] if gemini_analysis.bill_date else now.strftime("%Y-%m")

        update_document = {
            "raw_text": raw_text,
            "store_name": gemini_analysis.store_name,
            "bill_date": gemini_analysis.bill_date,
            "month_key": month_key,
            "total_amount": _decimal_to_storage(gemini_analysis.total_amount),
            "currency": gemini_analysis.currency or "INR",
            "items": normalized_items,
            "gemini_payload": gemini_analysis.raw_payload,
            "analysis_provider": "gemini",
            "processed_at": datetime.utcnow(),
            "status": BillStatus.DONE.value,
        }
        db[RECEIPTS_COLLECTION].update_one({"_id": receipt_id}, {"$set": update_document})
        try:
            from app.services.budget_service import sync_budget_alerts

            sync_budget_alerts(db=db, user_id=user_id, month=month_key)
        except Exception:
            pass
    except Exception as exc:
        db[RECEIPTS_COLLECTION].update_one(
            {"_id": receipt_id},
            {
                "$set": {
                    "status": BillStatus.FAILED.value,
                    "processed_at": datetime.utcnow(),
                    "processing_error": str(exc),
                }
            },
        )
        if isinstance(exc, GeminiServiceError):
            raise
        raise

    refreshed_bill = get_bill_by_id(db=db, user_id=user_id, bill_id=str(receipt_id))
    if refreshed_bill is None:
        raise RuntimeError("Uploaded bill could not be reloaded after processing.")
    return refreshed_bill


def _normalize_gemini_items(items) -> list[dict]:
    normalized_items: list[dict] = []
    for item in items:
        total_value = item.total_value
        if total_value is None and item.qty is not None and item.rate is not None:
            total_value = item.qty * item.rate

        normalized_items.append(
            {
                "id": str(uuid4()),
                "hsn": item.hsn,
                "product_name": item.product_name,
                "normalized_name": _normalize_item_name(item.product_name),
                "qty": _decimal_to_storage(item.qty),
                "rate": _decimal_to_storage(item.rate),
                "total_value": _decimal_to_storage(total_value),
                "price_per_unit": _decimal_to_storage(item.rate or _safe_divide(total_value, item.qty)),
                "name": item.product_name,
                "quantity": _decimal_to_storage(item.qty),
                "unit_price": _decimal_to_storage(item.rate),
                "total_price": _decimal_to_storage(total_value),
                "category": categorize_item_name(item.product_name),
                "confidence_score": "0.95",
            }
        )
    return normalized_items


def _serialize_bill_summary(document: dict) -> dict:
    return {
        "id": str(document["_id"]),
        "source_file_name": document.get("source_file_name"),
        "store_name": document.get("store_name"),
        "bill_date": document.get("bill_date"),
        "uploaded_at": document.get("uploaded_at"),
        "status": document.get("status", BillStatus.PENDING.value),
        "total_amount": document.get("total_amount"),
        "currency": document.get("currency", "INR"),
    }


def _serialize_bill_detail(document: dict) -> dict:
    detail = _serialize_bill_summary(document)
    detail.update(
        {
            "raw_text": document.get("raw_text"),
            "image_url": document.get("image_url"),
            "processed_at": document.get("processed_at"),
            "items": document.get("items") or [],
            "gemini_payload": document.get("gemini_payload"),
            "analysis_provider": document.get("analysis_provider"),
        }
    )
    return detail


def _decimal_to_storage(value: Decimal | None) -> str | None:
    if value is None:
        return None
    return format(value, "f")


def _safe_divide(total_value: Decimal | None, quantity: Decimal | None) -> Decimal | None:
    if total_value is None or quantity in (None, Decimal("0")):
        return None
    try:
        return total_value / quantity
    except Exception:
        return None


def _normalize_item_name(value: str) -> str:
    normalized = re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()
    return normalized


def _coerce_object_id(value: str) -> ObjectId | None:
    try:
        return ObjectId(value)
    except (InvalidId, TypeError):
        return None
