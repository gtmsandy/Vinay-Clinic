"""SUPER_ADMIN audit log and clinic-scoped role management endpoints."""

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.core.rate_limit import enforce_rate_limit
from app.db.session import get_db
from app.schemas.common import AuditLogItemResponse, AuditLogPageResponse, GrantRoleRequest
from app.security.rbac import AuthenticatedActor, record_audit_log, require_roles

router = APIRouter(tags=["admin"])


@router.get("/audit/events", response_model=AuditLogPageResponse)
def list_audit_events(
    request: Request,
    page: int = Query(default=1, ge=1, le=1000),
    page_size: int = Query(default=25, ge=1, le=100),
    actor: AuthenticatedActor = Depends(require_roles("SUPER_ADMIN")),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AuditLogPageResponse:
    """List clinic-scoped audit logs (SUPER_ADMIN + MFA required)."""
    enforce_rate_limit(
        request,
        "general",
        backend=settings.rate_limit_backend,
        db=db,
        actor_id=str(actor.user_id),
    )
    offset = (page - 1) * page_size
    total = int(db.execute(text("SELECT COUNT(*) FROM audit_logs")).scalar_one())
    rows = (
        db.execute(
            text(
                """
            SELECT id, action, resource_type, resource_id, outcome, correlation_id, created_at
            FROM audit_logs
            ORDER BY created_at DESC
            LIMIT :limit OFFSET :offset
            """
            ),
            {"limit": page_size, "offset": offset},
        )
        .mappings()
        .all()
    )

    return AuditLogPageResponse(
        items=[AuditLogItemResponse(**dict(r)) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("/admin/roles/grant")
def grant_role(
    body: GrantRoleRequest,
    request: Request,
    actor: AuthenticatedActor = Depends(require_roles("SUPER_ADMIN")),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict[str, str]:
    """Assign an approved role within the admin's clinic scope."""
    enforce_rate_limit(
        request,
        "general",
        backend=settings.rate_limit_backend,
        db=db,
        actor_id=str(actor.user_id),
    )
    target_user = (
        db.execute(
            text("SELECT id, clinic_id FROM users WHERE id = :uid"),
            {"uid": body.target_user_id},
        )
        .mappings()
        .first()
    )
    if target_user is None or target_user["clinic_id"] != actor.clinic_id:
        raise AppError("USER_NOT_FOUND", "Target user not found in clinic scope.", status_code=404)

    role_row = (
        db.execute(
            text("SELECT id FROM roles WHERE name = :name"),
            {"name": body.role_name},
        )
        .mappings()
        .first()
    )
    if role_row is None:
        raise AppError("ROLE_NOT_FOUND", "Invalid role.", status_code=400)

    db.execute(
        text(
            """
            INSERT INTO user_roles (id, user_id, role_id, clinic_id, granted_by_user_id)
            VALUES (gen_random_uuid(), :uid, :rid, :cid, :granted_by)
            ON CONFLICT (user_id, role_id, clinic_id) DO NOTHING
            """
        ),
        {
            "uid": body.target_user_id,
            "rid": role_row["id"],
            "cid": actor.clinic_id,
            "granted_by": actor.user_id,
        },
    )

    if body.role_name in ("DOCTOR", "SUPER_ADMIN"):
        db.execute(
            text("UPDATE users SET mfa_required = true WHERE id = :uid"),
            {"uid": body.target_user_id},
        )

    record_audit_log(
        db,
        action="ROLE_GRANTED",
        resource_type="user_roles",
        resource_id=str(body.target_user_id),
        outcome="SUCCESS",
        clinic_id=actor.clinic_id,
        actor_user_id=actor.user_id,
        metadata={"role_name": body.role_name},
    )
    return {"status": "granted", "role_name": body.role_name}
