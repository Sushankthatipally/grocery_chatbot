from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
import base64
import json
import re

import httpx

from app.core.config import settings


@dataclass
class GeminiReceiptItem:
    hsn: str | None
    product_name: str
    qty: Decimal | None
    rate: Decimal | None
    total_value: Decimal | None


@dataclass
class GeminiReceiptAnalysis:
    store_name: str | None
    bill_date: str | None
    total_amount: Decimal | None
    currency: str
    items: list[GeminiReceiptItem]
    raw_payload: dict


class GeminiServiceError(RuntimeError):
    """Raised when Gemini cannot complete a request."""


class GeminiService:
    async def analyze_receipt(
        self,
        file_path: str,
        mime_type: str,
        ocr_text: str | None = None,
    ) -> GeminiReceiptAnalysis:
        prompt = """
You are a receipt analyzer.
Read the uploaded grocery receipt and return JSON only.

Return an object with this exact shape:
{
  "store_name": string | null,
  "bill_date": "YYYY-MM-DD" | null,
  "total_amount": number | null,
  "currency": "INR",
  "items": [
    {
      "hsn": string | null,
      "product_name": string,
      "qty": number | null,
      "rate": number | null,
      "total_value": number | null
    }
  ]
}

Rules:
- Return valid JSON only. Do not wrap it in markdown.
- Use null for unknown values.
- Keep item names clean and human-readable.
- bill_date must be YYYY-MM-DD when you can infer it.
- total_amount should be the final receipt total, not subtotal or tax.
- items should only contain line items actually found on the receipt.
""".strip()

        text_context = (ocr_text or "").strip()
        parts = [{"text": prompt}]
        if text_context:
            parts.append(
                {
                    "text": (
                        "OCR text extracted from the same receipt is provided below as supporting "
                        f"context:\n{text_context[:16000]}"
                    )
                }
            )
        parts.append(
            {
                "inline_data": {
                    "mime_type": mime_type,
                    "data": self._encode_file(file_path),
                }
            }
        )

        payload = {
            "contents": [
                {
                    "role": "user",
                    "parts": parts,
                }
            ],
            "generationConfig": {
                "responseMimeType": "application/json",
                "temperature": 0.1,
            },
        }

        response_payload = await self._generate_content(payload)
        response_text = self._extract_text(response_payload)
        parsed_json = self._extract_json(response_text)
        if isinstance(parsed_json, list):
            parsed_json = {
                "store_name": None,
                "bill_date": None,
                "total_amount": None,
                "currency": "INR",
                "items": parsed_json,
            }

        if not isinstance(parsed_json, dict):
            raise GeminiServiceError("Gemini did not return a valid receipt JSON object.")

        items_payload = parsed_json.get("items") or []
        if not isinstance(items_payload, list):
            raise GeminiServiceError("Gemini returned receipt items in an invalid format.")

        items = [self._coerce_receipt_item(item) for item in items_payload if isinstance(item, dict)]
        currency = str(parsed_json.get("currency") or "INR").upper()

        return GeminiReceiptAnalysis(
            store_name=self._clean_nullable_string(parsed_json.get("store_name")),
            bill_date=self._normalize_date(parsed_json.get("bill_date")),
            total_amount=self._coerce_decimal(parsed_json.get("total_amount")),
            currency=currency,
            items=items,
            raw_payload=parsed_json,
        )

    async def answer_from_purchase_history(
        self,
        user_message: str,
        purchase_history: list[dict],
    ) -> str:
        prompt = f"""
You are a helpful grocery assistant.
Answer the user's question using only the purchase history JSON below.
If the answer is not present in the data, say exactly: "I don't have a record of that."
Respond as a concise natural-language answer, not JSON.
If the answer involves money, include the currency from the data when it is available.
Prefer a short sentence over a bare number.

Purchase history JSON:
{json.dumps(purchase_history, ensure_ascii=True, default=str)}

User question:
{user_message}

Answer in plain text only.
""".strip()

        payload = {
            "contents": [
                {
                    "role": "user",
                    "parts": [{"text": prompt}],
                }
            ],
            "generationConfig": {
                "temperature": 0.2,
            },
        }
        response_payload = await self._generate_content(payload)
        answer = self._extract_text(response_payload).strip()
        if not answer:
            raise GeminiServiceError("Gemini returned an empty chatbot response.")
        return answer

    async def _generate_content(self, payload: dict) -> dict:
        api_key = settings.gemini_api_key.strip()
        if not api_key:
            raise GeminiServiceError("GEMINI_API_KEY is not configured.")

        url = f"{settings.gemini_api_base_url.rstrip('/')}/models/{settings.gemini_model}:generateContent"
        async with httpx.AsyncClient(timeout=settings.gemini_timeout_seconds) as client:
            response = await client.post(
                url,
                headers={
                    "Content-Type": "application/json",
                    "x-goog-api-key": api_key,
                },
                json=payload,
            )

        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise GeminiServiceError(
                f"Gemini request failed with status {response.status_code}: {response.text}"
            ) from exc

        return response.json()

    def _extract_text(self, payload: dict) -> str:
        candidates = payload.get("candidates") or []
        if not candidates:
            raise GeminiServiceError(f"Gemini returned no candidates: {payload}")

        text_parts: list[str] = []
        for candidate in candidates:
            parts = ((candidate.get("content") or {}).get("parts")) or []
            for part in parts:
                text = part.get("text")
                if text:
                    text_parts.append(text)

        text = "\n".join(part.strip() for part in text_parts if part.strip()).strip()
        if not text:
            raise GeminiServiceError(f"Gemini response did not contain text parts: {payload}")
        return text

    def _extract_json(self, raw_text: str):
        cleaned = raw_text.replace("```json", "").replace("```", "").strip()
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            object_match = re.search(r"\{.*\}", cleaned, re.DOTALL)
            if object_match:
                return json.loads(object_match.group(0))
            list_match = re.search(r"\[.*\]", cleaned, re.DOTALL)
            if list_match:
                return json.loads(list_match.group(0))
            raise GeminiServiceError("Gemini response was not valid JSON.")

    def _coerce_receipt_item(self, payload: dict) -> GeminiReceiptItem:
        product_name = self._clean_nullable_string(payload.get("product_name"))
        if not product_name:
            raise GeminiServiceError("Gemini returned a receipt item without product_name.")

        return GeminiReceiptItem(
            hsn=self._clean_nullable_string(payload.get("hsn")),
            product_name=product_name,
            qty=self._coerce_decimal(payload.get("qty")),
            rate=self._coerce_decimal(payload.get("rate")),
            total_value=self._coerce_decimal(payload.get("total_value")),
        )

    def _normalize_date(self, value) -> str | None:
        token = self._clean_nullable_string(value)
        if not token:
            return None

        date_formats = (
            "%Y-%m-%d",
            "%d-%m-%Y",
            "%d/%m/%Y",
            "%d-%m-%y",
            "%d/%m/%y",
            "%d %b %Y",
            "%d %B %Y",
        )
        for date_format in date_formats:
            try:
                return datetime.strptime(token, date_format).date().isoformat()
            except ValueError:
                continue
        return token if re.fullmatch(r"\d{4}-\d{2}-\d{2}", token) else None

    def _coerce_decimal(self, value) -> Decimal | None:
        if value is None or value == "":
            return None
        text = str(value).strip().replace(",", "")
        try:
            return Decimal(text)
        except InvalidOperation:
            return None

    def _clean_nullable_string(self, value) -> str | None:
        if value is None:
            return None
        text = str(value).strip()
        return text or None

    def _encode_file(self, file_path: str) -> str:
        return base64.b64encode(Path(file_path).read_bytes()).decode("utf-8")


gemini_service = GeminiService()
