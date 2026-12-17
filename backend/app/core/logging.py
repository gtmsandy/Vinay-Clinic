"""Structured logging with correlation ID propagation and sensitive field redaction."""

import logging
from collections.abc import MutableMapping
from contextvars import ContextVar
from typing import Any

import structlog

correlation_id_ctx: ContextVar[str] = ContextVar("correlation_id", default="-")

_REDACTED_KEYS = frozenset(
    {
        "authorization",
        "set-cookie",
        "password",
        "secret",
        "token",
        "otp",
        "code",
        "cookie",
        "csrf_secret",
        "mfa_encryption_key",
        "clinical_notes",
        "private_notes",
        "diagnosis",
        "message",
        "body",
    }
)


def _redact_sensitive(
    _logger: Any, _method_name: str, event_dict: MutableMapping[str, Any]
) -> MutableMapping[str, Any]:
    event_dict["correlation_id"] = correlation_id_ctx.get("-")
    for key in list(event_dict.keys()):
        lowered = key.lower()
        if lowered in _REDACTED_KEYS or any(
            marker in lowered for marker in ("password", "secret", "token", "otp")
        ):
            event_dict[key] = "[REDACTED]"
    return event_dict


def configure_logging(environment: str) -> None:
    """Configure structured JSON logging suitable for local dev and production."""
    log_level = logging.DEBUG if environment == "development" else logging.INFO
    logging.basicConfig(level=log_level, format="%(message)s")

    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            _redact_sensitive,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(log_level),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> Any:
    """Return a bound structlog logger."""
    return structlog.get_logger(name)
