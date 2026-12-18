"""Public clinic metadata endpoints (bounded in-memory cache, zero PHI)."""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Request
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.cache import BoundedTTLCache
from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.core.rate_limit import enforce_rate_limit
from app.db.session import get_db
from app.schemas.common import PublicClinicResponse

router = APIRouter(prefix="/public", tags=["public"])
_public_cache: BoundedTTLCache[PublicClinicResponse] = BoundedTTLCache(
    max_items=16,
    ttl_seconds=60,
)


@router.get("/clinic", response_model=PublicClinicResponse)
def get_public_clinic(
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> PublicClinicResponse:
    """Return non-sensitive clinic metadata, emergency notice, and feature flags."""
    enforce_rate_limit(
        request,
        "general",
        backend=settings.rate_limit_backend,
        db=db,
    )

    cached = _public_cache.get("default_clinic")
    if cached is not None:
        return cached

    clinic_row = (
        db.execute(
            text(
                """
            SELECT c.id, c.name, c.timezone, c.currency,
                   cs.emergency_notice_en, cs.emergency_notice_ne, cs.operating_hours_summary,
                   cs.public_display_name, cs.public_doctor_name, cs.public_doctor_qualification,
                   cs.public_doctor_registration, cs.public_doctor_designation, cs.public_address,
                   cs.public_address_is_provisional, cs.dda_number, cs.pan_number,
                   cs.public_phone_display
            FROM clinics c
            JOIN clinic_settings cs ON cs.clinic_id = c.id
            WHERE c.is_active = true
            ORDER BY c.created_at ASC
            LIMIT 1
            """
            )
        )
        .mappings()
        .first()
    )

    if clinic_row is None:
        raise AppError("CLINIC_NOT_FOUND", "Clinic information unavailable.", status_code=404)

    flags_rows = (
        db.execute(
            text("SELECT flag_key, is_enabled FROM feature_flags WHERE clinic_id = :cid"),
            {"cid": clinic_row["id"]},
        )
        .mappings()
        .all()
    )

    payload = PublicClinicResponse(
        clinic_id=clinic_row["id"],
        name=clinic_row["name"],
        timezone=clinic_row["timezone"],
        currency=clinic_row["currency"],
        emergency_notice_en=clinic_row["emergency_notice_en"],
        emergency_notice_ne=clinic_row["emergency_notice_ne"],
        operating_hours_summary=dict(clinic_row["operating_hours_summary"] or {}),
        feature_flags={row["flag_key"]: bool(row["is_enabled"]) for row in flags_rows},
        public_display_name=clinic_row["public_display_name"],
        public_doctor_name=clinic_row["public_doctor_name"],
        public_doctor_qualification=clinic_row["public_doctor_qualification"],
        public_doctor_registration=clinic_row["public_doctor_registration"],
        public_doctor_designation=clinic_row["public_doctor_designation"],
        public_address=clinic_row["public_address"],
        public_address_is_provisional=bool(clinic_row["public_address_is_provisional"]),
        dda_number=clinic_row["dda_number"],
        pan_number=clinic_row["pan_number"],
        public_phone_display=clinic_row["public_phone_display"],
    )
    _public_cache.set("default_clinic", payload)
    return payload


@router.get("/waiting-room")
def get_public_waiting_room(
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict[str, object]:
    """Return only operational tokens for screens visible in the waiting room."""
    enforce_rate_limit(request, "general", backend=settings.rate_limit_backend, db=db)
    clinic = (
        db.execute(text("SELECT id, name FROM clinics WHERE is_active ORDER BY created_at LIMIT 1"))
        .mappings()
        .first()
    )
    if clinic is None:
        raise AppError("CLINIC_NOT_FOUND", "Clinic information unavailable.", status_code=404)
    rows = (
        db.execute(
            text("""
        SELECT token_label, state, checked_in_at
        FROM public_waiting_room_tokens
        WHERE clinic_id=:cid AND local_date=(TIMEZONE('Asia/Kathmandu', NOW()))::date
          AND state IN ('WAITING','CALLED','IN_CONSULTATION')
        ORDER BY checked_in_at, token_label
        LIMIT 8
    """),
            {"cid": clinic["id"]},
        )
        .mappings()
        .all()
    )
    current = next((row["token_label"] for row in rows if row["state"] == "IN_CONSULTATION"), None)
    return {
        "clinic_name": clinic["name"],
        "current_token": current,
        "waiting_tokens": [row["token_label"] for row in rows if row["state"] == "WAITING"],
        "called_tokens": [row["token_label"] for row in rows if row["state"] == "CALLED"],
        "updated_at": datetime.now(UTC),
    }
