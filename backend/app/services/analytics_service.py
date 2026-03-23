from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation

from pymongo.database import Database

from app.models.bill import BillStatus

RECEIPTS_COLLECTION = "receipts"


def get_monthly_analytics(db: Database, user_id: str, month: str | None = None) -> dict:
    month_key, month_start, month_end = _resolve_month_range(month)
    documents = list(
        db[RECEIPTS_COLLECTION]
        .find({"user_id": user_id, "status": BillStatus.DONE.value})
        .sort("uploaded_at", -1)
    )
    scoped_documents = [
        document
        for document in documents
        if _in_month(_effective_bill_date(document), month_start, month_end)
    ]

    total_spend = sum((_decimal(document.get("total_amount")) for document in scoped_documents), Decimal("0"))
    bill_count = len(scoped_documents)
    average_bill = total_spend / bill_count if bill_count else Decimal("0")
    largest_bill_document = max(
        scoped_documents,
        key=lambda document: _decimal(document.get("total_amount")) or Decimal("0"),
        default=None,
    )

    daily_spend = defaultdict(lambda: Decimal("0"))
    daily_bill_count = defaultdict(int)
    category_totals = defaultdict(lambda: {"amount": Decimal("0"), "count": 0})
    store_totals = defaultdict(lambda: {"amount": Decimal("0"), "bill_count": 0})
    item_totals = defaultdict(
        lambda: {
            "amount": Decimal("0"),
            "quantity": Decimal("0"),
            "store_name": "",
            "category": None,
            "display_name": "",
        }
    )

    for document in scoped_documents:
        bill_date = _effective_bill_date(document)
        bill_total = _decimal(document.get("total_amount"))
        store_name = _safe_name(document.get("store_name"))
        if bill_date is not None:
            daily_spend[bill_date] += bill_total
            daily_bill_count[bill_date] += 1
        store_totals[store_name]["amount"] += bill_total
        store_totals[store_name]["bill_count"] += 1

        for item in document.get("items") or []:
            quantity = _decimal(item.get("qty") or item.get("quantity"))
            total_value = _decimal(item.get("total_value") or item.get("total_price"))
            rate = _decimal(item.get("rate") or item.get("unit_price"))
            if total_value == Decimal("0") and quantity > 0 and rate > 0:
                total_value = quantity * rate

            category = _safe_name(item.get("category")) or "Uncategorized"
            normalized_name = _normalize_name(item.get("normalized_name") or item.get("product_name") or item.get("name"))
            display_name = _safe_name(item.get("product_name") or item.get("name") or normalized_name.title())

            category_totals[category]["amount"] += total_value
            category_totals[category]["count"] += 1
            item_totals[normalized_name]["amount"] += total_value
            item_totals[normalized_name]["quantity"] += quantity
            item_totals[normalized_name]["store_name"] = store_name
            item_totals[normalized_name]["category"] = category
            item_totals[normalized_name]["display_name"] = display_name

    recent_bills = [_serialize_bill_summary(document) for document in scoped_documents[:5]]
    trend = _build_month_trend(month_start, month_end, daily_spend, daily_bill_count)
    category_breakdown = _build_breakdown(category_totals, total_spend)
    store_breakdown = _build_breakdown(store_totals, total_spend, include_count_name="bill_count")
    top_items = _build_top_items(item_totals)

    return {
        "month": month_key,
        "generated_at": datetime.utcnow(),
        "total_spend": _number(total_spend),
        "bill_count": bill_count,
        "average_bill": _number(average_bill),
        "largest_bill": _serialize_bill_summary(largest_bill_document) if largest_bill_document else None,
        "recent_bills": recent_bills,
        "trend": trend,
        "category_breakdown": category_breakdown,
        "store_breakdown": store_breakdown,
        "top_items": top_items,
    }


def _build_month_trend(
    month_start: date,
    month_end: date,
    daily_spend: dict[date, Decimal],
    daily_bill_count: dict[date, int],
) -> list[dict]:
    points: list[dict] = []
    current = month_start
    while current < month_end:
        points.append(
            {
                "date": current,
                "spend": _number(daily_spend.get(current, Decimal("0"))),
                "bill_count": daily_bill_count.get(current, 0),
            }
        )
        current += timedelta(days=1)
    return points


def _build_breakdown(
    totals: dict[str, dict[str, Decimal | int]],
    grand_total: Decimal,
    *,
    include_count_name: str = "count",
) -> list[dict]:
    breakdown: list[dict] = []
    for name, payload in sorted(totals.items(), key=lambda item: item[1]["amount"], reverse=True):
        amount = payload["amount"]
        count = int(payload.get(include_count_name, 0))
        breakdown.append(
            {
                "name": name,
                "amount": _number(amount),
                "share": _number((amount / grand_total * Decimal("100")) if grand_total > 0 else Decimal("0")),
                "count": count,
            }
        )
    return breakdown


def _build_top_items(item_totals: dict[str, dict[str, Decimal | str | None]]) -> list[dict]:
    items: list[dict] = []
    for normalized_name, payload in sorted(item_totals.items(), key=lambda item: item[1]["amount"], reverse=True):
        amount = payload["amount"]
        quantity = payload["quantity"]
        if amount <= 0:
            continue
        items.append(
            {
                "name": payload["display_name"] or normalized_name.title(),
                "normalized_name": normalized_name,
                "amount": _number(amount),
                "quantity": _number(quantity),
                "store_name": payload["store_name"] or "Unknown Store",
                "category": payload["category"],
            }
        )
    return items[:8]


def _serialize_bill_summary(document: dict | None) -> dict | None:
    if not document:
        return None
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


def _effective_bill_date(document: dict) -> date | None:
    bill_date = document.get("bill_date")
    if isinstance(bill_date, date) and not isinstance(bill_date, datetime):
        return bill_date
    if isinstance(bill_date, datetime):
        return bill_date.date()
    if isinstance(bill_date, str):
        try:
            return date.fromisoformat(bill_date)
        except ValueError:
            pass

    uploaded_at = document.get("uploaded_at")
    if isinstance(uploaded_at, datetime):
        return uploaded_at.date()
    return None


def _resolve_month_range(month: str | None) -> tuple[str, date, date]:
    if month is None:
        today = datetime.utcnow().date()
        month_key = today.strftime("%Y-%m")
    else:
        try:
            month_key = date.fromisoformat(f"{month[:7]}-01").strftime("%Y-%m")
        except ValueError as exc:
            raise ValueError("month must use YYYY-MM format") from exc

    month_start = date.fromisoformat(f"{month_key}-01")
    month_end = _next_month(month_start)
    return month_key, month_start, month_end


def _next_month(month_start: date) -> date:
    if month_start.month == 12:
        return date(month_start.year + 1, 1, 1)
    return date(month_start.year, month_start.month + 1, 1)


def _in_month(value: date | None, month_start: date, month_end: date) -> bool:
    return value is not None and month_start <= value < month_end


def _decimal(value) -> Decimal:
    if value is None or value == "":
        return Decimal("0")
    if isinstance(value, Decimal):
        return value
    try:
        return Decimal(str(value).replace(",", ""))
    except (InvalidOperation, ValueError):
        return Decimal("0")


def _number(value: Decimal) -> float:
    return float(value)


def _safe_name(value) -> str:
    text = str(value or "").strip()
    return text or "Unknown"


def _normalize_name(value) -> str:
    text = str(value or "").strip().lower()
    text = text.replace("-", " ")
    text = " ".join(text.split())
    return text or "unknown-item"
