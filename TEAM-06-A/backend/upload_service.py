from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Any

from config import get_env_int, load_backend_env

load_backend_env()

ALLOWED_EXTENSIONS = {"csv", "xml"}
MAX_UPLOAD_SIZE_BYTES = get_env_int("MAX_UPLOAD_SIZE_BYTES", 100 * 1024 * 1024)
UPLOAD_DIR = Path(__file__).resolve().parent / "uploads" / "raw"

ALLOWED_MIME_TYPES = {
    "csv": {
        "application/octet-stream",
        "application/vnd.ms-excel",
        "text/csv",
        "text/plain",
    },
    "xml": {
        "application/octet-stream",
        "application/xml",
        "text/xml",
    },
}


def _normalized_content_type(content_type: str | None) -> str:
    if not content_type:
        return ""
    return content_type.split(";", 1)[0].strip().lower()


def _normalize_extension(value: str | None) -> str:
    if value is None:
        return ""
    return value.strip().lower().lstrip(".")


def _validate_file_bytes(file_bytes: bytes) -> str | None:
    if not file_bytes:
        return "Request body is empty"

    if len(file_bytes) > MAX_UPLOAD_SIZE_BYTES:
        max_size_mb = MAX_UPLOAD_SIZE_BYTES / (1024 * 1024)
        return f"File too large. Max size is {max_size_mb:.0f} MB"

    return None


def _validate_extension_and_mime(extension: str, content_type: str) -> str | None:
    if extension not in ALLOWED_EXTENSIONS:
        return "Only .csv and .xml files are allowed"

    if content_type and content_type not in ALLOWED_MIME_TYPES[extension]:
        return f"Invalid content type for .{extension}"

    return None


def extract_upload_payload(request_obj: Any, forced_extension: str | None = None) -> tuple[dict[str, bytes | str] | None, int, str | None]:
    """
    Extract and validate upload payload from Flask request.
    Supports multipart/form-data (request.files) and raw bytes body.
    """
    normalized_forced_ext = _normalize_extension(forced_extension)

    if request_obj.files:
        upload = request_obj.files.get("file")
        if upload is None:
            upload = next(iter(request_obj.files.values()), None)

        if upload is None:
            return None, 400, "No file part in request"

        filename = upload.filename or ""
        filename_ext = _normalize_extension(filename.rsplit(".", 1)[-1] if "." in filename else "")
        extension = normalized_forced_ext or filename_ext

        if normalized_forced_ext and filename_ext and normalized_forced_ext != filename_ext:
            return None, 400, f"Endpoint expects .{normalized_forced_ext} file"

        content_type = _normalized_content_type(getattr(upload, "mimetype", ""))
        file_bytes = upload.read()
    else:
        extension = normalized_forced_ext
        content_type = _normalized_content_type(request_obj.content_type)
        file_bytes = request_obj.get_data()

    ext_error = _validate_extension_and_mime(extension, content_type)
    if ext_error:
        return None, 400, ext_error

    bytes_error = _validate_file_bytes(file_bytes)
    if bytes_error:
        return None, 400, bytes_error

    return {"bytes": file_bytes, "extension": extension}, 200, None


def save_upload(file_bytes: bytes, extension: str) -> str:
    """Save uploaded content using millisecond timestamp naming."""
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = int(time.time() * 1000)
    file_name = f"{timestamp}.{extension}"
    destination = UPLOAD_DIR / file_name

    # Avoid collisions if two uploads happen in the same millisecond.
    suffix = 1
    while destination.exists():
        file_name = f"{timestamp}_{suffix}.{extension}"
        destination = UPLOAD_DIR / file_name
        suffix += 1

    destination.write_bytes(file_bytes)
    return file_name
