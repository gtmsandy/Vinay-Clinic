"""Liveness and readiness probes without leaking infrastructure details."""

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.db.session import get_db
from app.schemas.common import HealthResponse

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/live", response_model=HealthResponse)
def liveness() -> HealthResponse:
    """Process liveness check."""
    return HealthResponse(status="ok")


@router.get("/ready", response_model=HealthResponse)
def readiness(
    db: Session = Depends(get_db), settings: Settings = Depends(get_settings)
) -> HealthResponse:
    """Verify connectivity, schema revision, and required native-auth configuration."""
    try:
        revision = db.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
        if revision != "0010_waiting_room_public_read":
            raise RuntimeError("database schema is not at the application revision")
        if settings.require_privileged_mfa and (
            len(settings.csrf_secret) < 32 or len(settings.mfa_encryption_key) < 32
        ):
            raise RuntimeError("native authentication secrets are not configured")
    except Exception as exc:
        raise AppError(
            code="SERVICE_UNAVAILABLE",
            message="Service is not ready.",
            status_code=503,
        ) from exc
    return HealthResponse(status="ready")
