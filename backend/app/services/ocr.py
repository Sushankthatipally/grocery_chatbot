from __future__ import annotations

from io import BytesIO
from pathlib import Path
import shutil

from app.core.config import settings

IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp"}


class OCRProcessingError(RuntimeError):
    """Raised when receipt OCR cannot be completed."""


class OCRService:
    def __init__(self) -> None:
        self._google_client = None

    async def extract_text(self, stored_path: str, source_file_name: str | None = None) -> str:
        file_path = Path(stored_path)
        if not file_path.exists():
            raise OCRProcessingError(f"OCR source file does not exist: {stored_path}")

        suffix = file_path.suffix.lower()
        if suffix == ".pdf":
            return self._extract_text_from_pdf(file_path)
        if suffix in IMAGE_SUFFIXES:
            return self._extract_text_from_image(file_path)

        raise OCRProcessingError(
            f"Unsupported file type for OCR: {source_file_name or file_path.name}"
        )

    def _extract_text_from_pdf(self, file_path: Path) -> str:
        embedded_text = self._extract_embedded_pdf_text(file_path)
        if embedded_text:
            return embedded_text

        page_images = self._render_pdf_pages(file_path)
        return self._ocr_images(page_images, file_path.name)

    def _extract_text_from_image(self, file_path: Path) -> str:
        image = self._load_image(file_path)
        return self._ocr_images([image], file_path.name)

    def _extract_embedded_pdf_text(self, file_path: Path) -> str:
        try:
            from pypdf import PdfReader
        except ImportError:
            return ""

        try:
            reader = PdfReader(str(file_path))
        except Exception:
            return ""

        extracted_pages: list[str] = []
        for index, page in enumerate(reader.pages):
            if index >= settings.max_ocr_pages:
                break
            text = (page.extract_text() or "").strip()
            if text:
                extracted_pages.append(text)

        return "\n\n".join(extracted_pages).strip()

    def _render_pdf_pages(self, file_path: Path) -> list[object]:
        try:
            import fitz
        except ImportError as exc:
            raise OCRProcessingError(
                "PyMuPDF is required to OCR scanned PDFs. Run pip install -r requirements.txt."
            ) from exc

        try:
            from PIL import Image
        except ImportError as exc:
            raise OCRProcessingError(
                "Pillow is required to process PDF pages. Run pip install -r requirements.txt."
            ) from exc

        page_images: list[object] = []
        with fitz.open(file_path) as document:
            page_count = min(document.page_count, settings.max_ocr_pages)
            for page_index in range(page_count):
                page = document.load_page(page_index)
                pixmap = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
                image = Image.frombytes("RGB", (pixmap.width, pixmap.height), pixmap.samples)
                page_images.append(image)

        if not page_images:
            raise OCRProcessingError(f"No OCR pages could be rendered from {file_path.name}.")
        return page_images

    def _load_image(self, file_path: Path) -> object:
        try:
            from PIL import Image
        except ImportError as exc:
            raise OCRProcessingError(
                "Pillow is required to process image uploads. Run pip install -r requirements.txt."
            ) from exc

        with Image.open(file_path) as image:
            return image.convert("RGB")

    def _ocr_images(self, images: list[object], source_name: str) -> str:
        provider = settings.ocr_provider

        if provider in {"auto", "google"} and self._google_credentials_available():
            try:
                text = self._ocr_images_with_google(images)
                if text:
                    return text
            except Exception as exc:
                if provider == "google":
                    raise OCRProcessingError(f"Google Vision OCR failed for {source_name}: {exc}") from exc

        if provider in {"auto", "tesseract"}:
            try:
                text = self._ocr_images_with_tesseract(images)
                if text:
                    return text
            except OCRProcessingError:
                if provider == "tesseract":
                    raise

        if provider == "google":
            raise OCRProcessingError(
                "Google OCR is selected but GOOGLE_APPLICATION_CREDENTIALS is not configured."
            )
        if provider == "tesseract":
            raise OCRProcessingError(
                "Tesseract OCR is selected but Tesseract is not installed or TESSERACT_CMD is not set."
            )

        raise OCRProcessingError(
            "No OCR backend is available. Configure Google Vision credentials or install Tesseract."
        )

    def _google_credentials_available(self) -> bool:
        credentials_path = settings.google_application_credentials.strip()
        return bool(credentials_path and Path(credentials_path).exists())

    def _get_google_client(self):
        if self._google_client is None:
            from google.cloud import vision

            self._google_client = vision.ImageAnnotatorClient()
        return self._google_client

    def _ocr_images_with_google(self, images: list[object]) -> str:
        from google.cloud import vision

        client = self._get_google_client()
        page_texts: list[str] = []
        for image in images:
            buffer = BytesIO()
            image.save(buffer, format="PNG")
            response = client.document_text_detection(
                image=vision.Image(content=buffer.getvalue())
            )
            if response.error.message:
                raise OCRProcessingError(response.error.message)
            text = (response.full_text_annotation.text or "").strip()
            if text:
                page_texts.append(text)

        return "\n\n".join(page_texts).strip()

    def _ocr_images_with_tesseract(self, images: list[object]) -> str:
        try:
            import pytesseract
        except ImportError as exc:
            raise OCRProcessingError(
                "pytesseract is not installed. Run pip install -r requirements.txt."
            ) from exc

        tesseract_cmd = self._resolve_tesseract_cmd()
        pytesseract.pytesseract.tesseract_cmd = tesseract_cmd

        page_texts: list[str] = []
        for image in images:
            prepared = self._prepare_image_for_tesseract(image)
            text = pytesseract.image_to_string(
                prepared,
                lang=settings.ocr_language,
                config="--oem 3 --psm 6",
            ).strip()
            if text:
                page_texts.append(text)

        return "\n\n".join(page_texts).strip()

    def _resolve_tesseract_cmd(self) -> str:
        configured_cmd = settings.tesseract_cmd.strip()
        candidates = [
            configured_cmd,
            shutil.which("tesseract") or "",
            r"C:\Program Files\Tesseract-OCR\tesseract.exe",
            r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        ]
        for candidate in candidates:
            if candidate and Path(candidate).exists():
                return candidate

        raise OCRProcessingError(
            "Tesseract is not installed. Install it and set TESSERACT_CMD if needed."
        )

    def _prepare_image_for_tesseract(self, image: object) -> object:
        try:
            from PIL import ImageFilter, ImageOps
        except ImportError as exc:
            raise OCRProcessingError(
                "Pillow is required to preprocess images for OCR. Run pip install -r requirements.txt."
            ) from exc

        grayscale = image.convert("L")
        enlarged = grayscale.resize((grayscale.width * 2, grayscale.height * 2))
        contrasted = ImageOps.autocontrast(enlarged)
        sharpened = contrasted.filter(ImageFilter.SHARPEN)
        return sharpened.point(lambda pixel: 0 if pixel < 165 else 255, mode="1")


ocr_service = OCRService()
