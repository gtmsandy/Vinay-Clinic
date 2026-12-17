"""Doctor Workspace summary endpoint (strictly requires DOCTOR role + MFA)."""

from fastapi import APIRouter, Depends, Request
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.rate_limit import enforce_rate_limit
from app.db.session import get_db
from app.schemas.common import DoctorWorkspaceSummaryResponse
from app.security.rbac import AuthenticatedActor, require_roles

router = APIRouter(prefix="/doctor", tags=["doctor"])


@router.get("/workspace-summary", response_model=DoctorWorkspaceSummaryResponse)
def get_workspace_summary(
    request: Request,
    actor: AuthenticatedActor = Depends(require_roles("DOCTOR")),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> DoctorWorkspaceSummaryResponse:
    """Return Phase 1 workspace metadata without fabricated clinical metrics."""
    enforce_rate_limit(
        request,
        "general",
        backend=settings.rate_limit_backend,
        db=db,
        actor_id=str(actor.user_id),
    )
    clinic = (
        db.execute(
            text("SELECT name, timezone, currency FROM clinics WHERE id = :cid"),
            {"cid": actor.clinic_id},
        )
        .mappings()
        .one()
    )

    flags = (
        db.execute(
            text("SELECT flag_key, is_enabled FROM feature_flags WHERE clinic_id = :cid"),
            {"cid": actor.clinic_id},
        )
        .mappings()
        .all()
    )

    return DoctorWorkspaceSummaryResponse(
        clinic_name=clinic["name"],
        timezone=clinic["timezone"],
        currency=clinic["currency"],
        roles=sorted(actor.roles),
        implemented_modules=[
            "identity_and_mfa",
            "rbac_and_rls",
            "clinic_configuration",
            "bilingual_ui_en_ne",
        ],
        pending_modules=[
            "appointments_and_queue_phase_2",
            "consultations_and_prescriptions_phase_3",
            "patient_records_and_family_phase_4",
            "billing_and_inventory_phase_5",
            "messaging_and_panchakarma_phase_6",
        ],
        feature_flags={row["flag_key"]: bool(row["is_enabled"]) for row in flags},
    )
