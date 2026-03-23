from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any

from bson import ObjectId
from bson.errors import InvalidId
from pymongo import ReturnDocument
from pymongo.database import Database

from app.services.analytics_service import get_monthly_analytics

MONTHLY_BUDGETS_COLLECTION = "monthly_budgets"
BUDGET_ALERTS_COLLECTION = "budget_alerts"


def get_monthly_budget_view(db: Database, user_id: str, month: str | None = None) -> dict:
    analytics = get_monthly_analytics(db=db, user_id=user_id, month=month)
    budget_document = _get_budget_document(db, user_id, analytics["month"])
    alerts = _sync_budget_alerts(
        db=db,
        user_id=user_id,
        month=analytics["month"],
        budget_document=budget_document,
        analytics=analytics,
    )
    category_spend_map = {entry["name"]: entry["amount"] for entry in analytics["category_breakdown"]}
    category_statuses = _build_category_statuses(budget_document, category_spend_map)

    total_budget = _number(_decimal(budget_document.get("total_budget"))) if budget_document else 0.0
    spent = analytics["total_spend"]
    remaining = total_budget - spent
    utilization = (spent / total_budget * 100) if total_budget > 0 else 0.0

    return {
        "month": analytics["month"],
        "currency": "INR",
        "total_budget": total_budget if budget_document else None,
        "total_spent": spent,
        "total_remaining": remaining if budget_document else None,
        "usage_ratio": utilization if budget_document else None,
        "status": _budget_status(total_budget, spent, budget_document),
        "category_budgets": category_statuses,
        "alerts": alerts,
        "updated_at": budget_document.get("updated_at") if budget_document else None,
        "notes": budget_document.get("notes") if budget_document else None,
    }


def upsert_monthly_budget(db: Database, user_id: str, month: str, payload: dict[str, Any]) -> dict:
    month_key = _resolve_month(month)
    now = datetime.utcnow()
    category_budget_map = _category_budget_map(payload.get("category_budgets") or [])
    document = {
        "user_id": user_id,
        "month": month_key,
        "total_budget": _decimal_to_storage(payload.get("total_budget")),
        "category_budgets": {str(name): _decimal_to_storage(value) for name, value in category_budget_map.items()},
        "warning_threshold_percent": float(payload.get("warning_threshold_percent", 80)),
        "critical_threshold_percent": float(payload.get("critical_threshold_percent", 100)),
        "notes": payload.get("notes"),
        "updated_at": now,
    }
    db[MONTHLY_BUDGETS_COLLECTION].update_one(
        {"user_id": user_id, "month": month_key},
        {"$set": document, "$setOnInsert": {"created_at": now}},
        upsert=True,
    )
    return get_monthly_budget_view(db=db, user_id=user_id, month=month_key)


def list_budget_alerts(db: Database, user_id: str, month: str | None = None, *, include_dismissed: bool = False) -> list[dict]:
    criteria: dict[str, Any] = {"user_id": user_id}
    if month:
        criteria["month"] = _resolve_month(month)
    if not include_dismissed:
        criteria["dismissed_at"] = None

    cursor = db[BUDGET_ALERTS_COLLECTION].find(criteria).sort("created_at", -1)
    return [_serialize_alert(document) for document in cursor]


def dismiss_budget_alert(db: Database, user_id: str, month: str, alert_id: str) -> dict:
    object_id = _coerce_object_id(alert_id)
    if object_id is None:
        raise ValueError("Invalid alert id.")

    updated = db[BUDGET_ALERTS_COLLECTION].find_one_and_update(
        {"_id": object_id, "user_id": user_id, "month": _resolve_month(month)},
        {"$set": {"dismissed_at": datetime.utcnow(), "updated_at": datetime.utcnow()}},
        return_document=ReturnDocument.AFTER,
    )
    if updated is None:
        raise ValueError("Alert not found.")
    return _serialize_alert(updated)


def sync_budget_alerts(db: Database, user_id: str, month: str, analytics: dict | None = None) -> list[dict]:
    budget_document = _get_budget_document(db, user_id, month)
    analytics = analytics or get_monthly_analytics(db=db, user_id=user_id, month=month)
    return _sync_budget_alerts(
        db=db,
        user_id=user_id,
        month=month,
        budget_document=budget_document,
        analytics=analytics,
    )


def _sync_budget_alerts(
    db: Database,
    user_id: str,
    month: str,
    budget_document: dict | None,
    analytics: dict,
) -> list[dict]:
    now = datetime.utcnow()
    budget_document = budget_document or {}
    alerts: list[dict] = []
    total_budget = _decimal(budget_document.get("total_budget"))
    spent = _decimal(analytics.get("total_spend"))
    warning_threshold = _number(_decimal(budget_document.get("warning_threshold_percent") or 80))
    critical_threshold = _number(_decimal(budget_document.get("critical_threshold_percent") or 100))

    if total_budget > 0:
        utilization = _number(spent / total_budget * Decimal("100"))
        if utilization >= critical_threshold:
            alerts.append(
                _alert_payload(
                    month=month,
                    scope="total",
                    category=None,
                    severity="exceeded",
                    message=f"You have spent {utilization:.1f}% of your monthly budget.",
                    threshold_percent=critical_threshold,
                    current_spend=spent,
                    budget=total_budget,
                    related_bill_ids=_related_bill_ids(db, user_id, month),
                )
            )
        elif utilization >= warning_threshold:
            alerts.append(
                _alert_payload(
                    month=month,
                    scope="total",
                    category=None,
                    severity="warning",
                    message=f"You have spent {utilization:.1f}% of your monthly budget.",
                    threshold_percent=warning_threshold,
                    current_spend=spent,
                    budget=total_budget,
                    related_bill_ids=_related_bill_ids(db, user_id, month),
                )
            )

    category_budget_map = {
        str(name): _decimal(value)
        for name, value in (budget_document.get("category_budgets") or {}).items()
    }
    category_spend_map = {entry["name"]: _decimal(entry["amount"]) for entry in analytics.get("category_breakdown", [])}
    for category_name, category_budget in category_budget_map.items():
        if category_budget <= 0:
            continue
        category_spent = category_spend_map.get(category_name, Decimal("0"))
        utilization = _number(category_spent / category_budget * Decimal("100")) if category_budget > 0 else 0.0
        if utilization >= critical_threshold:
            alerts.append(
                _alert_payload(
                    month=month,
                    scope="category",
                    category=category_name,
                    severity="exceeded",
                    message=f"{category_name} spending is at {utilization:.1f}% of its budget.",
                    threshold_percent=critical_threshold,
                    current_spend=category_spent,
                    budget=category_budget,
                    related_bill_ids=_related_bill_ids(db, user_id, month, category_name),
                )
            )
        elif utilization >= warning_threshold:
            alerts.append(
                _alert_payload(
                    month=month,
                    scope="category",
                    category=category_name,
                    severity="warning",
                    message=f"{category_name} spending is at {utilization:.1f}% of its budget.",
                    threshold_percent=warning_threshold,
                    current_spend=category_spent,
                    budget=category_budget,
                    related_bill_ids=_related_bill_ids(db, user_id, month, category_name),
                )
            )

    upserted_alerts: list[dict] = []
    for alert in alerts:
        query = {"user_id": user_id, "month": month, "alert_code": alert["alert_code"]}
        stored = db[BUDGET_ALERTS_COLLECTION].find_one_and_update(
            query,
            {
                "$set": {
                    "user_id": user_id,
                    "month": month,
                    "alert_code": alert["alert_code"],
                    "scope": alert["scope"],
                    "category": alert["category"],
                    "severity": alert["severity"],
                    "message": alert["message"],
                    "current_spend": alert["current_spend"],
                    "budget": alert["budget"],
                    "related_bill_ids": alert["related_bill_ids"],
                    "dismissed_at": None,
                    "updated_at": now,
                },
                "$setOnInsert": {"created_at": now},
            },
            upsert=True,
            return_document=ReturnDocument.AFTER,
        )
        if stored is not None:
            upserted_alerts.append(_serialize_alert(stored))
    return upserted_alerts


def _build_category_statuses(budget_document: dict | None, category_spend_map: dict[str, float]) -> list[dict]:
    category_budgets = (budget_document or {}).get("category_budgets") or {}
    statuses: list[dict] = []
    all_categories = set(category_budgets.keys()) | set(category_spend_map.keys())
    for name in sorted(all_categories):
        value = category_budgets.get(name, 0)
        budget = _number(_decimal(value))
        spent = category_spend_map.get(name, 0.0)
        remaining = budget - spent
        utilization = (spent / budget * 100) if budget > 0 else 0.0
        statuses.append(
            {
                "category": name,
                "budget": budget,
                "spent": spent,
                "remaining": remaining,
                "usage_ratio": utilization,
                "status": _line_status(budget, spent, budget_document),
            }
        )
    return statuses


def _budget_status(total_budget: float, spent: float, budget_document: dict | None) -> str:
    if total_budget <= 0 or budget_document is None or budget_document.get("total_budget") is None:
        return "not_set"
    warning_threshold = float((budget_document or {}).get("warning_threshold_percent") or 80)
    critical_threshold = float((budget_document or {}).get("critical_threshold_percent") or 100)
    utilization = (spent / total_budget * 100) if total_budget > 0 else 0.0
    if utilization >= critical_threshold:
        return "exceeded"
    if utilization >= warning_threshold:
        return "warning"
    return "healthy"


def _line_status(budget: float, spent: float, budget_document: dict | None) -> str:
    if budget <= 0:
        return "unset"
    warning_threshold = float((budget_document or {}).get("warning_threshold_percent") or 80)
    critical_threshold = float((budget_document or {}).get("critical_threshold_percent") or 100)
    utilization = (spent / budget * 100) if budget > 0 else 0.0
    if utilization >= critical_threshold:
        return "exceeded"
    if utilization >= warning_threshold:
        return "warning"
    return "healthy"


def _get_budget_document(db: Database, user_id: str, month: str) -> dict | None:
    return db[MONTHLY_BUDGETS_COLLECTION].find_one({"user_id": user_id, "month": _resolve_month(month)})


def _alert_payload(
    *,
    month: str,
    scope: str,
    category: str | None,
    severity: str,
    message: str,
    threshold_percent: float,
    current_spend: Decimal,
    budget: Decimal,
    related_bill_ids: list[str],
) -> dict:
    alert_code = f"{month}:{scope}:{_normalize_key(category or scope)}"
    return {
        "alert_code": alert_code,
        "month": month,
        "scope": scope,
        "category": category,
        "severity": severity,
        "message": message,
        "current_spend": _number(current_spend),
        "budget": _number(budget),
        "related_bill_ids": related_bill_ids,
    }


def _serialize_alert(document: dict) -> dict:
    return {
        "id": str(document["_id"]),
        "scope": document.get("scope"),
        "category": document.get("category"),
        "severity": document.get("severity"),
        "message": document.get("message"),
        "current_spend": _number(_decimal(document.get("current_spend"))),
        "budget": _number(_decimal(document.get("budget"))) if document.get("budget") is not None else 0.0,
        "related_bill_ids": document.get("related_bill_ids") or [],
    }


def _resolve_month(month: str) -> str:
    try:
        return date.fromisoformat(f"{month[:7]}-01").strftime("%Y-%m")
    except ValueError as exc:
        raise ValueError("month must use YYYY-MM format") from exc


def _decimal(value) -> Decimal:
    if value is None or value == "":
        return Decimal("0")
    if isinstance(value, Decimal):
        return value
    try:
        return Decimal(str(value).replace(",", ""))
    except (InvalidOperation, ValueError):
        return Decimal("0")


def _decimal_to_storage(value: float | Decimal | None) -> str | None:
    if value is None:
        return None
    return format(_decimal(value), "f")


def _number(value: Decimal) -> float:
    return float(value)


def _normalize_key(value: str) -> str:
    return "".join(character.lower() for character in str(value or "").strip() if character.isalnum())


def _coerce_object_id(value: str) -> ObjectId | None:
    try:
        return ObjectId(value)
    except (InvalidId, TypeError):
        return None


def _category_budget_map(category_budgets: list[dict[str, Any]]) -> dict[str, float]:
    budgets: dict[str, float] = {}
    for entry in category_budgets:
        category = str(entry.get("category") or "").strip()
        if not category:
            continue
        budgets[category] = float(entry.get("limit_amount") or 0)
    return budgets


def _related_bill_ids(db: Database, user_id: str, month: str, category: str | None = None) -> list[str]:
    receipts = list(
        db["receipts"].find({"user_id": user_id, "status": "done"}).sort("uploaded_at", -1)
    )
    month_prefix = f"{month[:7]}"
    bill_ids: list[str] = []
    for receipt in receipts:
        bill_month = str(receipt.get("month_key") or receipt.get("bill_date") or "")[:7]
        if bill_month != month_prefix:
            continue
        if category is None:
            bill_ids.append(str(receipt["_id"]))
            continue
        for item in receipt.get("items") or []:
            item_category = str(item.get("category") or "").strip()
            if item_category == category:
                bill_ids.append(str(receipt["_id"]))
                break
    return list(dict.fromkeys(bill_ids))
