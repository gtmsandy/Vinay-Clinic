"""Patient-scoped endpoints (RLS-enforced profile access)."""

# SQL projections are kept readable; all values remain bound parameters.
# ruff: noqa: E501

import uuid

from fastapi import APIRouter, Depends, Request
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.core.rate_limit import enforce_rate_limit
from app.db.session import get_db
from app.schemas.common import PatientDirectoryItem, PatientProfileRequest, PatientSummaryResponse
from app.security.phone import normalize_nepal_phone
from app.security.rbac import AuthenticatedActor, require_roles

router = APIRouter(prefix="/patients", tags=["patients"])


@router.get("/me", response_model=list[PatientSummaryResponse])
def list_my_patient_profiles(
    request: Request,
    actor: AuthenticatedActor = Depends(require_roles("PATIENT", "DOCTOR")),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> list[PatientSummaryResponse]:
    """Return patient profiles explicitly linked to the authenticated user (RLS-enforced)."""
    enforce_rate_limit(
        request,
        "general",
        backend=settings.rate_limit_backend,
        db=db,
        actor_id=str(actor.user_id),
    )
    rows = (
        db.execute(
            text(
                """
            SELECT p.id, p.clinic_id, p.patient_code, p.full_name, p.preferred_language,
                   upl.relationship_type, upl.access_level
            FROM patients p
            JOIN user_patient_links upl ON upl.patient_id = p.id
            WHERE upl.user_id = :uid AND upl.is_active = true AND p.is_active = true
            ORDER BY upl.relationship_type = 'SELF' DESC, p.created_at ASC
            """
            ),
            {"uid": actor.user_id},
        )
        .mappings()
        .all()
    )

    return [PatientSummaryResponse(**dict(row)) for row in rows]


@router.get("/{patient_id:uuid}", response_model=PatientSummaryResponse)
def get_patient_profile(
    patient_id: uuid.UUID,
    request: Request,
    actor: AuthenticatedActor = Depends(require_roles("PATIENT", "DOCTOR")),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> PatientSummaryResponse:
    """Fetch a single patient profile strictly scoped by RBAC and PostgreSQL RLS."""
    enforce_rate_limit(
        request,
        "patient_search",
        backend=settings.rate_limit_backend,
        db=db,
        actor_id=str(actor.user_id),
    )
    row = (
        db.execute(
            text(
                """
            SELECT p.id, p.clinic_id, p.patient_code, p.full_name, p.preferred_language,
                   COALESCE(upl.relationship_type, 'CLINIC_PATIENT') AS relationship_type,
                   COALESCE(upl.access_level, 'FULL') AS access_level
            FROM patients p
            LEFT JOIN user_patient_links upl
                ON upl.patient_id = p.id AND upl.user_id = :uid AND upl.is_active = true
            WHERE p.id = :pid AND p.is_active = true
            """
            ),
            {"uid": actor.user_id, "pid": patient_id},
        )
        .mappings()
        .first()
    )

    if row is None or (
        "DOCTOR" not in actor.roles and row["relationship_type"] == "CLINIC_PATIENT"
    ):
        raise AppError("PATIENT_NOT_FOUND", "Patient profile not found.", status_code=404)

    return PatientSummaryResponse(**dict(row))


@router.get("/search", response_model=list[PatientDirectoryItem])
def search_patients(
    q: str = "",
    page: int = 1,
    page_size: int = 25,
    actor: AuthenticatedActor = Depends(require_roles("DOCTOR")),
    db: Session = Depends(get_db),
) -> list[PatientDirectoryItem]:
    """Search only the authenticated doctor's clinic, with bounded server pagination."""
    if page < 1 or page_size < 1 or page_size > 100:
        raise AppError("INVALID_PAGINATION", "Pagination values are invalid.", 422)
    term = q.strip()[:100]
    rows = (
        db.execute(
            text(
                """
            SELECT p.id, p.clinic_id, p.patient_code, p.full_name, p.preferred_language,
                   'CLINIC_PATIENT' AS relationship_type, 'FULL' AS access_level,
                   p.created_at AS registration_date, p.is_active,
                   MAX(a.starts_at) FILTER (WHERE a.starts_at < TIMEZONE('utc', NOW())) AS last_appointment_at,
                   MIN(a.starts_at) FILTER (WHERE a.starts_at >= TIMEZONE('utc', NOW()) AND a.status NOT IN ('CANCELLED','COMPLETED','NO_SHOW')) AS upcoming_appointment_at
            FROM patients p
            LEFT JOIN appointments a ON a.patient_id = p.id
            WHERE p.clinic_id = :clinic_id
              AND (:term = '' OR p.full_name ILIKE '%' || :term || '%' OR p.patient_code ILIKE '%' || :term || '%' OR p.phone_e164 ILIKE '%' || :term || '%')
            GROUP BY p.id
            ORDER BY p.full_name, p.created_at DESC
            LIMIT :limit OFFSET :offset
            """
            ),
            {
                "clinic_id": actor.clinic_id,
                "term": term,
                "limit": page_size,
                "offset": (page - 1) * page_size,
            },
        )
        .mappings()
        .all()
    )
    return [PatientDirectoryItem(**dict(row)) for row in rows]


@router.post("/walk-in", response_model=PatientSummaryResponse, status_code=201)
def create_walkin_patient(
    body: PatientProfileRequest,
    actor: AuthenticatedActor = Depends(require_roles("DOCTOR")),
    db: Session = Depends(get_db),
) -> PatientSummaryResponse:
    """Create an unlinked walk-in profile; no account or password is created."""
    phone = normalize_nepal_phone(body.phone) if body.phone else None
    patient_id = uuid.uuid4()
    patient_code = f"PT-{uuid.uuid4().hex[:10].upper()}"
    db.execute(
        text(
            """
            INSERT INTO patients (id, clinic_id, patient_code, full_name, date_of_birth, age_years,
                gender, phone_e164, address, preferred_language, emergency_contact_name,
                emergency_contact_phone, is_walkin_unlinked, is_active)
            VALUES (:id, :clinic_id, :code, :name, :dob, :age, :gender, :phone, :address, :lang,
                :emergency_name, :emergency_phone, true, true)
            """
        ),
        {
            "id": patient_id,
            "clinic_id": actor.clinic_id,
            "code": patient_code,
            "name": body.full_name.strip(),
            "dob": body.date_of_birth,
            "age": body.age_years,
            "gender": body.gender,
            "phone": phone,
            "address": body.address,
            "lang": body.preferred_language,
            "emergency_name": body.emergency_contact_name,
            "emergency_phone": body.emergency_contact_phone,
        },
    )
    return PatientSummaryResponse(
        id=patient_id,
        clinic_id=actor.clinic_id,
        patient_code=patient_code,
        full_name=body.full_name.strip(),
        preferred_language=body.preferred_language,
        relationship_type="CLINIC_PATIENT",
        access_level="FULL",
    )
