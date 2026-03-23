from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from statistics import mean

from pymongo.database import Database

from app.models.bill import BillStatus

RECEIPTS_COLLECTION = "receipts"


def get_recommendations(db: Database, user_id: str, month: str | None = None, limit: int = 10) -> dict:
    documents = list(
        db[RECEIPTS_COLLECTION]
        .find({"user_id": user_id, "status": BillStatus.DONE.value})
        .sort("uploaded_at", -1)
    )
    if month:
        month_key, month_start, month_end = _resolve_month_range(month)
        documents = [document for document in documents if _in_month(_effective_bill_date(document), month_start, month_end)]
    else:
        month_key = None

    product_buckets: dict[str, list[dict]] = defaultdict(list)
    store_totals: dict[str, dict[str, Decimal | int]] = defaultdict(lambda: {"amount": Decimal("0"), "item_count": 0, "cheapest_picks": 0})

    for document in documents:
        store_name = _safe_name(document.get("store_name"))
        for item in document.get("items") or []:
            normalized_name = _normalize_name(item.get("normalized_name") or item.get("product_name") or item.get("name"))
            display_name = _safe_name(item.get("product_name") or item.get("name") or normalized_name.title())
            quantity = _decimal(item.get("qty") or item.get("quantity"))
            rate = _decimal(item.get("rate") or item.get("unit_price") or item.get("price_per_unit"))
            total = _decimal(item.get("total_value") or item.get("total_price"))
            if rate <= 0 and quantity > 0 and total > 0:
                rate = total / quantity
            if total <= 0 and quantity > 0 and rate > 0:
                total = quantity * rate
            if rate <= 0 and total > 0:
                rate = total

            product_buckets[normalized_name].append(
                {
                    "display_name": display_name,
                    "normalized_name": normalized_name,
                    "quantity": quantity,
                    "unit_price": rate,
                    "total": total,
                    "store_name": store_name,
                    "bill_id": str(document["_id"]),
                    "bill_date": document.get("bill_date"),
                    "category": _safe_name(item.get("category")) if item.get("category") else None,
                }
            )

    recommendations: list[dict] = []
    for normalized_name, entries in product_buckets.items():
        if not entries:
            continue

        store_groups: dict[str, list[Decimal]] = defaultdict(list)
        for entry in entries:
            store_groups[entry["store_name"]].append(entry["unit_price"])

        if not store_groups:
            continue

        store_averages = {
            store: mean([float(price) for price in prices])
            for store, prices in store_groups.items()
            if prices
        }
        cheapest_store, cheapest_unit_price = min(store_averages.items(), key=lambda item: item[1])
        all_unit_prices = [float(entry["unit_price"]) for entry in entries if entry["unit_price"] > 0]
        if not all_unit_prices:
            continue

        quantities = [float(entry["quantity"]) for entry in entries if entry["quantity"] > 0]
        suggested_quantity = mean(quantities) if quantities else 1.0
        average_unit_price = mean(all_unit_prices)
        savings_vs_average = max(0.0, (average_unit_price - cheapest_unit_price) * suggested_quantity)
        estimated_total = cheapest_unit_price * suggested_quantity
        related_bill_ids = list(dict.fromkeys(entry["bill_id"] for entry in entries))
        observed_stores = list(dict.fromkeys(entry["store_name"] for entry in entries))
        category_counter = Counter(entry["category"] for entry in entries if entry.get("category"))
        category = category_counter.most_common(1)[0][0] if category_counter else None
        display_name = Counter(entry["display_name"] for entry in entries).most_common(1)[0][0]
        confidence = min(1.0, 0.35 + 0.12 * len(entries) + 0.08 * len(store_groups))

        recent_seen = max(
            (
                entry["bill_date"]
                for entry in entries
                if entry.get("bill_date")
            ),
            default=None,
        )
        recent_seen_text = str(recent_seen) if recent_seen is not None else None
        reason = (
            f"Based on {len(observed_stores)} store history points, {cheapest_store} currently "
            f"offers the best average unit price for {display_name}."
        )

        recommendations.append(
            {
                "item_name": display_name,
                "normalized_name": normalized_name,
                "suggested_quantity": round(suggested_quantity, 2),
                "recommended_store": cheapest_store,
                "best_unit_price": round(cheapest_unit_price, 2),
                "estimated_total_price": round(estimated_total, 2),
                "recent_average_price": round(average_unit_price, 2),
                "estimated_savings": round(savings_vs_average, 2),
                "confidence": round(confidence, 2),
                "purchase_count": len(entries),
                "supporting_store_count": len(observed_stores),
                "last_seen": recent_seen_text,
                "reason": reason,
            }
        )

        store_totals[cheapest_store]["cheapest_picks"] += 1
        store_totals[cheapest_store]["amount"] += Decimal(str(estimated_total))
        store_totals[cheapest_store]["item_count"] += 1

    recommendations.sort(key=lambda item: (item["estimated_savings"], item["purchase_count"]), reverse=True)
    recommendations = recommendations[:limit]

    total_potential_savings = round(sum(item["estimated_savings"] for item in recommendations), 2)
    summary = (
        f"Found {len(recommendations)} item recommendations with an estimated savings of "
        f"INR {total_potential_savings:.2f}."
    )
    return {
        "month": month_key,
        "currency": "INR",
        "generated_at": datetime.utcnow(),
        "summary": summary,
        "items": recommendations,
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


def _resolve_month_range(month: str) -> tuple[str, date, date]:
    try:
        month_key = date.fromisoformat(f"{month[:7]}-01").strftime("%Y-%m")
        month_start = date.fromisoformat(f"{month_key}-01")
    except ValueError as exc:
        raise ValueError("month must use YYYY-MM format") from exc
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


def _safe_name(value) -> str:
    text = str(value or "").strip()
    return text or "Unknown"


def _normalize_name(value) -> str:
    text = str(value or "").strip().lower()
    text = text.replace("-", " ")
    text = " ".join(text.split())
    return text or "unknown-item"
