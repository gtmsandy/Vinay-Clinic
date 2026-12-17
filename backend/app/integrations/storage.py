"""Private medical storage abstraction (out-of-tree local dev / private S3 prod)."""

import hashlib
import uuid
from pathlib import Path
from typing import Protocol

from app.core.errors import AppError

ALLOWED_MAGIC_SIGNATURES: dict[str, bytes] = {
    "application/pdf": b"%PDF-",
    "image/png": b"\x89PNG\r\n\x1a\n",
    "image/jpeg": b"\xff\xd8\xff",
}


class StorageProvider(Protocol):
    """Abstract private storage contract."""

    def save_quarantined(self, content: bytes, declared_mime: str) -> tuple[str, str]:
        """Validate signature, store under unpredictable key, return (object_key, sha256)."""
        ...

    def read_bytes(self, object_key: str) -> bytes:
        """Read bytes safely after authorization checks."""
        ...


def validate_file_signature(content: bytes, declared_mime: str, max_bytes: int) -> None:
    """Validate upload byte size and actual magic-byte header (never trust extensions)."""
    if not content:
        raise AppError("EMPTY_UPLOAD", "Uploaded file is empty.", status_code=422)
    if len(content) > max_bytes:
        raise AppError("UPLOAD_TOO_LARGE", "Uploaded file exceeds size limit.", status_code=413)
    expected_prefix = ALLOWED_MAGIC_SIGNATURES.get(declared_mime)
    if expected_prefix is None or not content.startswith(expected_prefix):
        raise AppError(
            "INVALID_FILE_SIGNATURE",
            "Only valid PDF, PNG, or JPEG files are allowed.",
            status_code=422,
        )


class LocalPrivateStorageProvider:
    """Out-of-tree local filesystem storage for development (never inside web/repo roots)."""

    def __init__(self, base_dir: str, max_bytes: int) -> None:
        self._base_dir = Path(base_dir).resolve()
        self._quarantine_dir = self._base_dir / "quarantine"
        self._max_bytes = max_bytes
        self._quarantine_dir.mkdir(parents=True, exist_ok=True)

    def save_quarantined(self, content: bytes, declared_mime: str) -> tuple[str, str]:
        validate_file_signature(content, declared_mime, self._max_bytes)
        digest = hashlib.sha256(content).hexdigest()
        object_key = f"quarantine/{uuid.uuid4()}"
        target = (self._base_dir / object_key).resolve()
        if not target.is_relative_to(self._base_dir):
            raise AppError("INVALID_STORAGE_PATH", "Invalid storage path.", status_code=400)
        target.write_bytes(content)
        return object_key, digest

    def read_bytes(self, object_key: str) -> bytes:
        # Strict path-traversal prevention
        if ".." in object_key or object_key.startswith(("/", "\\")):
            raise AppError("INVALID_STORAGE_PATH", "Invalid object key.", status_code=400)
        target = (self._base_dir / object_key).resolve()
        if not target.is_relative_to(self._base_dir) or not target.is_file():
            raise AppError("FILE_NOT_FOUND", "Document not found.", status_code=404)
        return target.read_bytes()
