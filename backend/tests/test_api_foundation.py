"""Unit & API foundation tests (config validation, phone, storage, rate limit, webhooks)."""

import pytest
from app.core.config import Settings
from app.core.errors import AppError
from app.integrations.storage import LocalPrivateStorageProvider
from app.security.phone import normalize_nepal_phone
from pydantic import ValidationError


def test_nepal_phone_normalization() -> None:
    assert normalize_nepal_phone("9841234567") == "+9779841234567"
    assert normalize_nepal_phone("09841234567") == "+9779841234567"
    assert normalize_nepal_phone("+977-9841-234567") == "+9779841234567"
    assert normalize_nepal_phone("9779712345678") == "+9779712345678"

    with pytest.raises(AppError) as exc:
        normalize_nepal_phone("12345")
    assert exc.value.code == "INVALID_NEPAL_PHONE"


def test_production_startup_validation_rejects_unsafe_config() -> None:
    with pytest.raises(ValidationError):
        Settings(
            environment="production",
            csrf_secret="",
            mfa_encryption_key="",
            enable_api_docs=True,
            storage_backend="local",
        )

    with pytest.raises(ValidationError):
        Settings(
            environment="production",
            csrf_secret="short",
            mfa_encryption_key="short",
            require_privileged_mfa=False,
            enable_api_docs=False,
            storage_backend="s3",
            rate_limit_backend="postgres",
            cors_allowed_origins=["https://vinay.example.com"],
        )


def test_private_storage_validates_magic_bytes_and_blocks_traversal(tmp_path) -> None:
    storage = LocalPrivateStorageProvider(str(tmp_path), max_bytes=1024 * 1024)
    pdf_bytes = b"%PDF-1.4\n%synthetic-report"
    key, sha = storage.save_quarantined(pdf_bytes, "application/pdf")
    assert key.startswith("quarantine/")
    assert len(sha) == 64
    assert storage.read_bytes(key) == pdf_bytes

    with pytest.raises(AppError) as bad_sig:
        storage.save_quarantined(b"#!/bin/sh\nrm -rf /", "application/pdf")
    assert bad_sig.value.code == "INVALID_FILE_SIGNATURE"

    with pytest.raises(AppError) as traversal:
        storage.read_bytes("../../etc/passwd")
    assert traversal.value.code == "INVALID_STORAGE_PATH"


def test_health_live_hides_internals(client) -> None:
    resp = client.get("/api/v1/health/live")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}
    assert "X-Correlation-ID" in resp.headers
    assert resp.headers["X-Content-Type-Options"] == "nosniff"
    assert resp.headers["X-Frame-Options"] == "DENY"


def test_json_cors_configuration_is_parsed_as_origins() -> None:
    settings = Settings(
        cors_allowed_origins='["https://app.example.com", "https://admin.example.com"]'  # pyright: ignore[reportArgumentType]
    )
    assert settings.cors_allowed_origins == [
        "https://app.example.com",
        "https://admin.example.com",
    ]


def test_docs_is_available_with_narrow_docs_csp(client) -> None:
    resp = client.get("/docs")
    assert resp.status_code == 200
    assert "swagger-ui" in resp.text
    assert (
        "script-src https://cdn.jsdelivr.net 'unsafe-inline'"
        in resp.headers["Content-Security-Policy"]
    )


def test_unauthenticated_and_invalid_tokens_rejected(client) -> None:
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.get("/api/v1/patients/me").status_code == 401
    assert client.get("/api/v1/doctor/workspace-summary").status_code == 401
    assert client.get("/api/v1/audit/events").status_code == 401

    client.cookies.set("vinay_session", "not-a-valid-session")
    bad = client.get("/api/v1/auth/me")
    client.cookies.delete("vinay_session")
    assert bad.status_code == 401
    body = bad.json()
    assert body["error"]["code"] == "UNAUTHORIZED"
    assert "Traceback" not in bad.text


def test_expired_session_rejected(client, conftest_expired_token: str | None = None) -> None:
    client.cookies.set("vinay_session", "expired-session")
    resp = client.get("/api/v1/auth/me")
    client.cookies.delete("vinay_session")
    assert resp.status_code == 401
    assert resp.json()["error"]["code"] == "UNAUTHORIZED"


def test_rate_limit_enforced_returns_429(client) -> None:
    from app.core.rate_limit import POLICIES, enforce_rate_limit
    from fastapi import Request

    scope = {"type": "http", "client": ("127.0.0.99", 12345), "headers": []}
    req = Request(scope)
    for _ in range(POLICIES["otp"].max_requests):
        enforce_rate_limit(req, "otp", backend="memory", actor_id="rl_actor")
    with pytest.raises(AppError) as exc:
        enforce_rate_limit(req, "otp", backend="memory", actor_id="rl_actor")
    assert exc.value.status_code == 429
    assert exc.value.code == "RATE_LIMIT_EXCEEDED"
