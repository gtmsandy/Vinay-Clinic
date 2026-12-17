"""Pytest fixtures for backend unit, API, and PostgreSQL RLS integration tests."""

import os

import pytest
from fastapi.testclient import TestClient

# Configure safe isolated testing environment defaults BEFORE importing app settings
os.environ.setdefault("ENVIRONMENT", "testing")
os.environ.setdefault("REQUIRE_PRIVILEGED_MFA", "true")
os.environ.setdefault("RATE_LIMIT_BACKEND", "memory")

from app.core.config import get_settings
from app.core.rate_limit import get_memory_limiter
from app.main import create_app


@pytest.fixture(autouse=True)
def _reset_rate_limiter() -> None:
    get_memory_limiter().clear()


@pytest.fixture()
def test_settings():
    get_settings.cache_clear()
    return get_settings()


@pytest.fixture()
def client(test_settings) -> TestClient:
    app = create_app(test_settings)
    return TestClient(app, raise_server_exceptions=False)
