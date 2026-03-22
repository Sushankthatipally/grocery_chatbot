from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile

from app.core.config import settings

ALLOWED_CONTENT_TYPES = {
    "application/pdf",
    "image/jpeg",
    "image/jpg",
    "image/png",
    "image/webp",
}


class StorageError(Exception):
    """Raised when a file upload cannot be saved."""


@dataclass
class StoredFile:
    file_name: str
    stored_path: str
    public_url: str


class LocalStorageService:
    def __init__(self, upload_dir: str):
        self.upload_dir = Path(upload_dir)
        self.upload_dir.mkdir(parents=True, exist_ok=True)

    async def save(self, upload: UploadFile) -> StoredFile:
        if upload.content_type not in ALLOWED_CONTENT_TYPES:
            raise StorageError("Only PDF, PNG, JPG, JPEG, and WEBP files are supported.")

        content = await upload.read()
        if not content:
            raise StorageError("Uploaded file is empty.")

        size_limit = settings.max_upload_size_mb * 1024 * 1024
        if len(content) > size_limit:
            raise StorageError(f"File exceeds the {settings.max_upload_size_mb} MB upload limit.")

        original_name = upload.filename or "receipt"
        extension = Path(original_name).suffix.lower() or ".bin"
        file_name = f"{uuid4()}{extension}"
        destination = self.upload_dir / file_name
        destination.write_bytes(content)

        return StoredFile(
            file_name=file_name,
            stored_path=str(destination.resolve()),
            public_url=f"/uploads/{file_name}",
        )


storage_service = LocalStorageService(upload_dir=settings.upload_dir)
