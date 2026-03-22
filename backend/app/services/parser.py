from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
import re


@dataclass
class ParsedBillItem:
    name: str
    quantity: Decimal | None
    unit_price: Decimal | None
    total_price: Decimal | None
    category: str | None
    confidence_score: Decimal | None


@dataclass
class ParsedBill:
    store_name: str | None
    bill_date: date | None
    total_amount: Decimal | None
    items: list[ParsedBillItem]


class ReceiptParsingError(RuntimeError):
    """Raised when OCR text cannot be parsed into a receipt shape."""


CATEGORY_KEYWORDS = {
    "milk": "Dairy",
    "cheese": "Dairy",
    "curd": "Dairy",
    "butter": "Dairy",
    "bread": "Bakery",
    "bun": "Bakery",
    "rice": "Staples",
    "atta": "Staples",
    "flour": "Staples",
    "salt": "Staples",
    "sugar": "Staples",
    "oil": "Staples",
    "tomato": "Vegetables",
    "onion": "Vegetables",
    "potato": "Vegetables",
    "carrot": "Vegetables",
    "apple": "Fruits",
    "banana": "Fruits",
    "orange": "Fruits",
    "mango": "Fruits",
    "soap": "Household",
    "detergent": "Household",
    "shampoo": "Household",
}


def categorize_item_name(item_name: str) -> str | None:
    lowered = item_name.lower()
    for keyword, category in CATEGORY_KEYWORDS.items():
        if keyword in lowered:
            return category
    return None

TOTAL_HINTS = (
    "grand total",
    "net amount",
    "net payable",
    "amount payable",
    "balance due",
    "bill total",
    "invoice total",
    "total",
)

NON_ITEM_HINTS = (
    "invoice",
    "bill no",
    "receipt no",
    "receipt #",
    "cashier",
    "gst",
    "cgst",
    "sgst",
    "igst",
    "tax",
    "discount",
    "round off",
    "subtotal",
    "sub total",
    "total",
    "amount payable",
    "balance due",
    "card",
    "cash",
    "change",
    "thank you",
    "customer copy",
    "phone",
    "mobile",
    "tel",
    "time",
    "date",
    "qty",
    "rate",
    "amount",
)

STORE_SKIP_HINTS = NON_ITEM_HINTS + (
    "fssai",
    "address",
    "pin",
    "www.",
    "http",
)

AMOUNT_PATTERN = re.compile(
    r"(?<![A-Za-z0-9])(?:rs\.?|inr|mrp|amt|amount|price|total|₹)?\s*"
    r"([0-9]{1,3}(?:[,\s][0-9]{3})*(?:[.,][0-9]{1,2})|[0-9]+(?:[.,][0-9]{1,2})?)",
    re.IGNORECASE,
)
TRAILING_PRICE_BLOCK_PATTERN = re.compile(
    r"(?:\s+(?:₹|rs\.?|inr)?\s*[0-9][0-9,\s]*(?:[.][0-9]{1,2})?){1,3}\s*$",
    re.IGNORECASE,
)
QTY_X_RATE_PATTERN = re.compile(
    r"(?P<qty>\d+(?:[.,]\d+)?)\s*(?:x|@)\s*(?P<unit>\d+(?:[.,]\d+)?)",
    re.IGNORECASE,
)

DATE_PATTERNS = [
    re.compile(r"\b(\d{4}[/-]\d{2}[/-]\d{2})\b"),
    re.compile(r"\b(\d{2}[/-]\d{2}[/-]\d{4})\b"),
    re.compile(r"\b(\d{2}[/-]\d{2}[/-]\d{2})\b"),
    re.compile(r"\b(\d{1,2}\s+[A-Za-z]{3,9}\s+\d{2,4})\b"),
]
DATE_FORMATS = (
    "%Y-%m-%d",
    "%Y/%m/%d",
    "%d-%m-%Y",
    "%d/%m/%Y",
    "%d-%m-%y",
    "%d/%m/%y",
    "%d %b %Y",
    "%d %B %Y",
    "%d %b %y",
    "%d %B %y",
)


class ParserService:
    async def parse_receipt(self, raw_text: str, source_file_name: str | None = None) -> ParsedBill:
        normalized_text = raw_text.strip()
        if not normalized_text:
            raise ReceiptParsingError("OCR returned no text to parse.")

        lines = self._normalize_lines(normalized_text)
        if not lines:
            raise ReceiptParsingError("OCR text did not contain any usable receipt lines.")

        store_name = self._extract_store_name(lines, source_file_name)
        bill_date = self._extract_bill_date(lines)
        total_amount = self._extract_total_amount(lines)
        items = self._extract_items(lines, total_amount)

        return ParsedBill(
            store_name=store_name,
            bill_date=bill_date,
            total_amount=total_amount,
            items=items,
        )

    def _normalize_lines(self, raw_text: str) -> list[str]:
        normalized_lines: list[str] = []
        for raw_line in raw_text.splitlines():
            line = re.sub(r"\s+", " ", raw_line).strip(" \t:-")
            if line:
                normalized_lines.append(line)
        return normalized_lines

    def _extract_store_name(self, lines: list[str], source_file_name: str | None) -> str | None:
        for line in lines[:8]:
            lowered = line.lower()
            if any(hint in lowered for hint in STORE_SKIP_HINTS):
                continue
            if len(self._extract_amounts(line)) > 0:
                continue
            if sum(character.isalpha() for character in line) < 3:
                continue
            if len(line) > 70:
                continue
            return line.title()

        if source_file_name:
            stem = Path(source_file_name).stem.replace("-", " ").replace("_", " ").strip()
            return stem.title() if stem else None
        return None

    def _extract_bill_date(self, lines: list[str]) -> date | None:
        for line in lines:
            for pattern in DATE_PATTERNS:
                match = pattern.search(line)
                if not match:
                    continue
                parsed = self._parse_date_token(match.group(1))
                if parsed:
                    return parsed
        return None

    def _parse_date_token(self, token: str) -> date | None:
        cleaned = re.sub(r"\s+", " ", token.strip())
        for date_format in DATE_FORMATS:
            try:
                return datetime.strptime(cleaned, date_format).date()
            except ValueError:
                continue
        return None

    def _extract_total_amount(self, lines: list[str]) -> Decimal | None:
        for line in reversed(lines):
            lowered = line.lower()
            if any(hint in lowered for hint in TOTAL_HINTS):
                amounts = self._extract_amounts(line)
                if amounts:
                    return amounts[-1]

        for line in reversed(lines[-12:]):
            amounts = self._extract_amounts(line)
            if amounts:
                return amounts[-1]
        return None

    def _extract_items(
        self,
        lines: list[str],
        total_amount: Decimal | None,
    ) -> list[ParsedBillItem]:
        items: list[ParsedBillItem] = []
        seen_signatures: set[tuple[str, str]] = set()

        for line in lines:
            lowered = line.lower()
            amounts = self._extract_amounts(line)
            if not amounts:
                continue
            if any(hint in lowered for hint in NON_ITEM_HINTS):
                continue

            item_total = amounts[-1]
            if total_amount is not None and "total" in lowered and item_total == total_amount:
                continue

            name = self._strip_price_block(line)
            name = re.sub(r"^[0-9-]{1,8}\s+", "", name).strip(" -:")
            name = re.sub(
                r"\s+\d+(?:[.,]\d+)?\s*(?:x|@)\s*\d*(?:[.,]\d+)?\s*$",
                "",
                name,
                flags=re.IGNORECASE,
            ).strip(" -:")
            if len(name) < 2:
                continue
            if sum(character.isalpha() for character in name) < 2:
                continue

            quantity, unit_price = self._extract_quantity_and_unit_price(line, amounts)
            category = self._categorize(name)
            confidence = Decimal("0.88") if quantity is not None or unit_price is not None else Decimal("0.72")
            signature = (name.lower(), f"{item_total:.2f}")
            if signature in seen_signatures:
                continue

            seen_signatures.add(signature)
            items.append(
                ParsedBillItem(
                    name=name.title(),
                    quantity=quantity,
                    unit_price=unit_price,
                    total_price=item_total,
                    category=category,
                    confidence_score=confidence,
                )
            )

        return items

    def _extract_quantity_and_unit_price(
        self,
        line: str,
        amounts: list[Decimal],
    ) -> tuple[Decimal | None, Decimal | None]:
        quantity: Decimal | None = None
        unit_price: Decimal | None = None

        qty_rate_match = QTY_X_RATE_PATTERN.search(line)
        if qty_rate_match:
            quantity = self._parse_decimal(qty_rate_match.group("qty"))
            unit_price = self._parse_decimal(qty_rate_match.group("unit"))
            return quantity, unit_price

        if len(amounts) >= 3:
            qty_candidate = amounts[-3]
            unit_candidate = amounts[-2]
            total_candidate = amounts[-1]
            if qty_candidate > 0 and qty_candidate <= 1000 and unit_candidate > 0 and total_candidate >= unit_candidate:
                return qty_candidate, unit_candidate

        return quantity, unit_price

    def _strip_price_block(self, line: str) -> str:
        stripped = TRAILING_PRICE_BLOCK_PATTERN.sub("", line).strip()
        return re.sub(r"\s+", " ", stripped)

    def _extract_amounts(self, line: str) -> list[Decimal]:
        amounts: list[Decimal] = []
        for match in AMOUNT_PATTERN.finditer(line):
            amount = self._parse_decimal(match.group(1))
            if amount is not None:
                amounts.append(amount)
        return amounts

    def _parse_decimal(self, value: str) -> Decimal | None:
        cleaned = value.strip().replace(" ", "")
        if "," in cleaned and "." in cleaned:
            cleaned = cleaned.replace(",", "")
        elif cleaned.count(",") == 1 and cleaned.count(".") == 0:
            integer_part, decimal_part = cleaned.split(",", 1)
            cleaned = f"{integer_part}.{decimal_part}" if len(decimal_part) <= 2 else f"{integer_part}{decimal_part}"
        else:
            cleaned = cleaned.replace(",", "")

        try:
            return Decimal(cleaned)
        except InvalidOperation:
            return None

    def _categorize(self, item_name: str) -> str | None:
        return categorize_item_name(item_name)


parser_service = ParserService()
