"""Cookie-session authentication, backend RBAC, RLS context, and audit logging."""

import json
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from fastapi import Cookie, Depends, Request
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.core.logging import correlation_id_ctx
from app.db.session import get_db, set_rls_context
from app.security.native import SESSION_COOKIE, hash_token

DEFAULT_CLINIC_UUID = uuid.UUID("00000000-0000-4000-8000-000000000001")
PRIVILEGED_ROLES = frozenset({"DOCTOR", "SUPER_ADMIN"})


@dataclass(frozen=True)
class AuthenticatedActor:
    user_id: uuid.UUID
    clinic_id: uuid.UUID
    roles: frozenset[str]
    full_name: str
    preferred_language: str
    mfa_verified: bool
    mfa_required: bool


def record_security_event(
    db: Session,
    *,
    event_type: str,
    severity: str = "MEDIUM",
    clinic_id: uuid.UUID | None = None,
    actor_user_id: uuid.UUID | None = None,
    details: dict[str, object] | None = None,
) -> None:
    db.execute(
        text("""INSERT INTO security_events (id, clinic_id, actor_user_id, event_type, severity, correlation_id, details_json)
        VALUES (gen_random_uuid(), :clinic_id, :actor_user_id, :event_type, :severity, :corr_id, CAST(:details AS jsonb))"""),
        {
            "clinic_id": clinic_id,
            "actor_user_id": actor_user_id,
            "event_type": event_type,
            "severity": severity,
            "corr_id": correlation_id_ctx.get("-"),
            "details": json.dumps(details or {}, default=str),
        },
    )


def record_audit_log(
    db: Session,
    *,
    action: str,
    resource_type: str,
    outcome: str,
    clinic_id: uuid.UUID | None = None,
    actor_user_id: uuid.UUID | None = None,
    resource_id: str | None = None,
    metadata: dict[str, object] | None = None,
) -> None:
    db.execute(
        text("""INSERT INTO audit_logs (id, clinic_id, actor_user_id, action, resource_type, resource_id, outcome, correlation_id, metadata_json)
        VALUES (gen_random_uuid(), :clinic_id, :actor_user_id, :action, :resource_type, :resource_id, :outcome, :corr_id, CAST(:metadata AS jsonb))"""),
        {
            "clinic_id": clinic_id,
            "actor_user_id": actor_user_id,
            "action": action,
            "resource_type": resource_type,
            "resource_id": resource_id,
            "outcome": outcome,
            "corr_id": correlation_id_ctx.get("-"),
            "metadata": json.dumps(metadata or {}, default=str),
        },
    )


def _get_current_actor(
    request: Request,
    session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    enforce_mfa: bool = True,
) -> AuthenticatedActor:
    if not session_token:
        raise AppError("UNAUTHORIZED", "Authentication required.", 401)
    try:
        row = (
            db.execute(
                text("""
        SELECT * FROM native_session_actor(:token_hash)
    """),
                {"token_hash": hash_token(session_token)},
            )
            .mappings()
            .first()
        )
    except Exception as exc:
        raise AppError("AUTH_UNAVAILABLE", "Authentication service is unavailable.", 503) from exc
    if row is None or row["expires_at"] <= datetime.now(UTC):
        raise AppError("UNAUTHORIZED", "Authentication required.", 401)
    if not row["is_active"]:
        raise AppError("ACCOUNT_DISABLED", "This account is inactive.", 403)
    roles = frozenset(row["role_names"] or [])
    if not roles:
        raise AppError("NO_ROLES_ASSIGNED", "Account has no assigned permissions.", 403)
    mfa_required = bool(row["mfa_required"] or roles & PRIVILEGED_ROLES)
    if (
        enforce_mfa
        and settings.require_privileged_mfa
        and roles & PRIVILEGED_ROLES
        and not row["mfa_verified"]
    ):
        raise AppError("MFA_REQUIRED", "Multi-factor authentication is required.", 403)
    actor = AuthenticatedActor(
        row["user_id"],
        row["clinic_id"],
        roles,
        row["full_name"],
        row["preferred_language"],
        bool(row["mfa_verified"]),
        mfa_required,
    )
    set_rls_context(
        db, user_id=str(actor.user_id), roles=tuple(actor.roles), clinic_id=str(actor.clinic_id)
    )
    request.state.actor_user_id = str(actor.user_id)
    return actor


def get_current_actor(
    request: Request,
    session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AuthenticatedActor:
    return _get_current_actor(request, session_token, db, settings, enforce_mfa=True)


def get_current_actor_for_mfa_setup(
    request: Request,
    session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AuthenticatedActor:
    return _get_current_actor(request, session_token, db, settings, enforce_mfa=False)


def require_roles(*allowed_roles: str):
    allowed = frozenset(allowed_roles)

    def dependency(
        actor: AuthenticatedActor = Depends(get_current_actor), db: Session = Depends(get_db)
    ) -> AuthenticatedActor:
        if not actor.roles & allowed:
            record_security_event(
                db,
                event_type="UNAUTHORIZED_ROLE_ACCESS",
                severity="HIGH",
                clinic_id=actor.clinic_id,
                actor_user_id=actor.user_id,
                details={"required_any": sorted(allowed), "actual": sorted(actor.roles)},
            )
            raise AppError("FORBIDDEN", "You do not have permission to perform this action.", 403)
        return actor

    return dependency
