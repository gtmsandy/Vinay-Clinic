"""Nepal phone number normalization and validation helpers."""

import re

from app.core.errors import AppError

_NEPAL_MOBILE_RE = re.compile(r"^9[678]\d{8}$")
_NEPAL_LANDLINE_RE = re.compile(r"^(?:1\d{7}|[2-9]\d{6,7})$")


def normalize_nepal_phone(raw_phone: str) -> str:
    """Normalize Nepal phone numbers to strict E.164 (+977...) format.

    Supports inputs like `9841234567`, `09841234567`, `+9779841234567`, `977-9841234567`.
    """
    cleaned = re.sub(r"[\s\-()]+", "", raw_phone.strip())
    if cleaned.startswith("+977"):
        national = cleaned[4:]
    elif cleaned.startswith("977") and len(cleaned) >= 12:
        national = cleaned[3:]
    elif cleaned.startswith("0"):
        national = cleaned[1:]
    else:
        national = cleaned

    if _NEPAL_MOBILE_RE.match(national) or _NEPAL_LANDLINE_RE.match(national):
        return f"+977{national}"

    raise AppError(
        code="INVALID_NEPAL_PHONE",
        message="Please enter a valid Nepalese phone number.",
        status_code=422,
    )
