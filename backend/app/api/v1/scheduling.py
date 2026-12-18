"""Phase 2 scheduling, appointment, queue, urgent-request, and notification APIs."""

# Query fragments are selected from fixed server-side strings; all user values are bound.
# ruff: noqa: E501, S608

import json
import uuid
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Header, Query, Request
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.db.session import get_db
from app.schemas.common import (
    AppointmentCreateRequest,
    AppointmentRescheduleRequest,
    AppointmentResponse,
    AvailabilityRequest,
    DoctorDirectoryItem,
    HoursRequest,
    NotificationResponse,
    QueueResponse,
    ScheduleExceptionRequest,
    ServiceCreateRequest,
    ServiceResponse,
    UrgentRequestCreate,
)
from app.security.rbac import AuthenticatedActor, record_audit_log, require_roles

router = APIRouter(tags=["scheduling"])
KATHMANDU = ZoneInfo("Asia/Kathmandu")
ACTIVE_APPOINTMENT_STATUSES = ("BOOKED", "CONFIRMED", "CHECKED_IN", "WAITING", "IN_CONSULTATION")


def _notify_patient(
    db: Session,
    clinic_id: uuid.UUID,
    patient_id: uuid.UUID,
    event_type: str,
    resource_id: uuid.UUID,
    message: str,
) -> None:
    db.execute(
        text("""
        INSERT INTO notifications (clinic_id, recipient_user_id, event_type, resource_type, resource_id, payload)
        SELECT :cid, l.user_id, :event, 'appointments', :rid, CAST(:payload AS jsonb)
        FROM user_patient_links l
        WHERE l.clinic_id=:cid AND l.patient_id=:pid AND l.is_active
        ON CONFLICT DO NOTHING
    """),
        {
            "cid": clinic_id,
            "pid": patient_id,
            "event": event_type,
            "rid": resource_id,
            "payload": json.dumps({"message": message}),
        },
    )


def _doctor(actor: AuthenticatedActor) -> None:
    if "DOCTOR" not in actor.roles:
        raise AppError("FORBIDDEN", "Doctor access is required.", 403)


def _service(db: Session, service_id: uuid.UUID, clinic_id: uuid.UUID):
    row = (
        db.execute(
            text(
                "SELECT * FROM consultation_services WHERE id=:id AND clinic_id=:cid AND is_active"
            ),
            {"id": service_id, "cid": clinic_id},
        )
        .mappings()
        .first()
    )
    if not row:
        raise AppError("SERVICE_NOT_FOUND", "Consultation service not found.", 404)
    return row


def _assert_patient_access(db: Session, actor: AuthenticatedActor, patient_id: uuid.UUID) -> None:
    if "DOCTOR" in actor.roles:
        return
    if not db.execute(
        text(
            "SELECT 1 FROM user_patient_links WHERE user_id=:uid AND patient_id=:pid AND is_active"
        ),
        {"uid": actor.user_id, "pid": patient_id},
    ).first():
        raise AppError(
            "PATIENT_ACCESS_DENIED", "You are not authorized for this patient profile.", 403
        )


def _assert_slot(
    db: Session,
    clinic_id: uuid.UUID,
    doctor_id: uuid.UUID,
    local_date: date,
    starts_at: datetime,
    duration: int,
) -> datetime:
    if starts_at.tzinfo is None:
        raise AppError("TIMEZONE_REQUIRED", "Appointment time must include a timezone.", 422)
    local = starts_at.astimezone(KATHMANDU)
    if local.date() != local_date:
        raise AppError("DATE_MISMATCH", "Appointment date does not match clinic local time.", 422)
    ends_at = starts_at + timedelta(minutes=duration)
    dow = local_date.weekday() + 1
    dow %= 7
    available = db.execute(
        text("""
        SELECT 1 FROM doctor_availability
        WHERE clinic_id=:cid AND doctor_user_id=:did AND day_of_week=:dow AND is_active
          AND (effective_from IS NULL OR effective_from <= :day)
          AND (effective_until IS NULL OR effective_until >= :day)
          AND window_start <= :start_time AND window_end >= :end_time
        LIMIT 1
    """),
        {
            "cid": clinic_id,
            "did": doctor_id,
            "dow": dow,
            "day": local_date,
            "start_time": local.time(),
            "end_time": (local + timedelta(minutes=duration)).time(),
        },
    ).first()
    exception = (
        db.execute(
            text("""
        SELECT exception_type, window_start, window_end FROM schedule_exceptions
        WHERE clinic_id=:cid AND local_date=:day AND (doctor_user_id IS NULL OR doctor_user_id=:did)
        ORDER BY doctor_user_id NULLS LAST LIMIT 1
    """),
            {"cid": clinic_id, "did": doctor_id, "day": local_date},
        )
        .mappings()
        .first()
    )
    blocked = bool(exception and exception["exception_type"] in ("HOLIDAY", "LEAVE", "BLOCKED"))
    if exception and exception["exception_type"] == "EXTENDED":
        available = True
    if not available or blocked:
        raise AppError("SLOT_UNAVAILABLE", "That appointment slot is not available.", 409)
    overlap = db.execute(
        text("""
        SELECT 1 FROM appointments WHERE clinic_id=:cid AND doctor_user_id=:did
          AND starts_at < :end_at AND ends_at > :start_at
          AND status = ANY(:statuses) FOR UPDATE
    """),
        {
            "cid": clinic_id,
            "did": doctor_id,
            "start_at": starts_at,
            "end_at": ends_at,
            "statuses": list(ACTIVE_APPOINTMENT_STATUSES),
        },
    ).first()
    if overlap:
        raise AppError("SLOT_UNAVAILABLE", "That appointment slot is already booked.", 409)
    return ends_at


def _appointment_response(row) -> AppointmentResponse:
    return AppointmentResponse(**dict(row))


@router.get("/services", response_model=list[ServiceResponse])
def get_services(
    actor: AuthenticatedActor = Depends(require_roles("PATIENT", "DOCTOR")),
    db: Session = Depends(get_db),
) -> list[ServiceResponse]:
    rows = (
        db.execute(
            text(
                "SELECT id, service_key, name_en, name_ne, description, duration_minutes, is_active FROM consultation_services WHERE clinic_id=:cid AND is_active ORDER BY name_en"
            ),
            {"cid": actor.clinic_id},
        )
        .mappings()
        .all()
    )
    return [ServiceResponse(**dict(row)) for row in rows]


@router.get("/doctors", response_model=list[DoctorDirectoryItem])
def get_doctors(
    actor: AuthenticatedActor = Depends(require_roles("PATIENT", "DOCTOR")),
    db: Session = Depends(get_db),
) -> list[DoctorDirectoryItem]:
    rows = (
        db.execute(
            text("""
        SELECT dp.user_id, dp.display_name
        FROM doctor_profiles dp
        WHERE dp.clinic_id=:cid AND dp.is_active
        ORDER BY dp.display_name
    """),
            {"cid": actor.clinic_id},
        )
        .mappings()
        .all()
    )
    return [DoctorDirectoryItem(**dict(row)) for row in rows]


@router.post("/services", response_model=ServiceResponse, status_code=201)
def create_service(
    body: ServiceCreateRequest,
    actor: AuthenticatedActor = Depends(require_roles("SUPER_ADMIN")),
    db: Session = Depends(get_db),
) -> ServiceResponse:
    row = (
        db.execute(
            text("""INSERT INTO consultation_services (clinic_id, service_key, name_en, name_ne, description, duration_minutes)
        VALUES (:cid,:key,:en,:ne,:description,:duration) RETURNING id, service_key, name_en, name_ne, description, duration_minutes, is_active"""),
            {
                "cid": actor.clinic_id,
                "key": body.service_key,
                "en": body.name_en,
                "ne": body.name_ne,
                "description": body.description,
                "duration": body.duration_minutes,
            },
        )
        .mappings()
        .one()
    )
    return ServiceResponse(**dict(row))


@router.get("/availability/slots")
def available_slots(
    service_id: uuid.UUID,
    doctor_user_id: uuid.UUID,
    local_date: date,
    actor: AuthenticatedActor = Depends(require_roles("PATIENT", "DOCTOR")),
    db: Session = Depends(get_db),
) -> list[dict[str, object]]:
    """Return backend-generated Kathmandu booking slots, never frontend-fabricated times."""
    service = _service(db, service_id, actor.clinic_id)
    dow = (local_date.weekday() + 1) % 7
    windows = (
        db.execute(
            text("""
        SELECT window_start, window_end, slot_duration_minutes FROM doctor_availability
        WHERE clinic_id=:cid AND doctor_user_id=:did AND day_of_week=:dow AND is_active
          AND (effective_from IS NULL OR effective_from <= :day)
          AND (effective_until IS NULL OR effective_until >= :day)
        ORDER BY window_start
    """),
            {"cid": actor.clinic_id, "did": doctor_user_id, "dow": dow, "day": local_date},
        )
        .mappings()
        .all()
    )
    exception = (
        db.execute(
            text(
                "SELECT exception_type,window_start,window_end FROM schedule_exceptions WHERE clinic_id=:cid AND local_date=:day AND (doctor_user_id IS NULL OR doctor_user_id=:did) ORDER BY doctor_user_id NULLS LAST LIMIT 1"
            ),
            {"cid": actor.clinic_id, "did": doctor_user_id, "day": local_date},
        )
        .mappings()
        .first()
    )
    if exception and exception["exception_type"] in ("HOLIDAY", "LEAVE", "BLOCKED"):
        return []
    result: list[dict[str, object]] = []
    for window in windows:
        cursor = datetime.combine(local_date, window["window_start"], KATHMANDU)
        end = datetime.combine(local_date, window["window_end"], KATHMANDU)
        duration = timedelta(minutes=service["duration_minutes"])
        while cursor + duration <= end:
            start_utc = cursor.astimezone(ZoneInfo("UTC"))
            end_utc = (cursor + duration).astimezone(ZoneInfo("UTC"))
            occupied = db.execute(
                text(
                    "SELECT 1 FROM appointments WHERE clinic_id=:cid AND doctor_user_id=:did AND starts_at < :end_at AND ends_at > :start_at AND status = ANY(:statuses) LIMIT 1"
                ),
                {
                    "cid": actor.clinic_id,
                    "did": doctor_user_id,
                    "start_at": start_utc,
                    "end_at": end_utc,
                    "statuses": list(ACTIVE_APPOINTMENT_STATUSES),
                },
            ).first()
            if not occupied:
                result.append({"starts_at": start_utc, "ends_at": end_utc})
            cursor += timedelta(minutes=window["slot_duration_minutes"])
    return result


@router.post("/clinic/hours", status_code=201)
def add_clinic_hours(
    body: HoursRequest,
    actor: AuthenticatedActor = Depends(require_roles("DOCTOR")),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    db.execute(
        text(
            "INSERT INTO clinic_hours (clinic_id, day_of_week, window_start, window_end) VALUES (:cid,:dow,:start,:end)"
        ),
        {
            "cid": actor.clinic_id,
            "dow": body.day_of_week,
            "start": body.window_start,
            "end": body.window_end,
        },
    )
    return {"status": "created"}


@router.post("/doctor/availability", status_code=201)
def add_doctor_availability(
    body: AvailabilityRequest,
    actor: AuthenticatedActor = Depends(require_roles("DOCTOR")),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    doctor_id = body.doctor_user_id or actor.user_id
    if doctor_id != actor.user_id and "SUPER_ADMIN" not in actor.roles:
        raise AppError("FORBIDDEN", "You may only configure your own availability.", 403)
    db.execute(
        text("""INSERT INTO doctor_availability (clinic_id, doctor_user_id, day_of_week, window_start, window_end, slot_duration_minutes, effective_from, effective_until)
        VALUES (:cid,:did,:dow,:start,:end,:duration,:from_date,:until_date)"""),
        {
            "cid": actor.clinic_id,
            "did": doctor_id,
            "dow": body.day_of_week,
            "start": body.window_start,
            "end": body.window_end,
            "duration": body.slot_duration_minutes,
            "from_date": body.effective_from,
            "until_date": body.effective_until,
        },
    )
    return {"status": "created"}


@router.post("/doctor/schedule-exceptions", status_code=201)
def add_schedule_exception(
    body: ScheduleExceptionRequest,
    actor: AuthenticatedActor = Depends(require_roles("DOCTOR")),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    doctor_id = body.doctor_user_id or actor.user_id
    if doctor_id != actor.user_id and "SUPER_ADMIN" not in actor.roles:
        raise AppError("FORBIDDEN", "You may only configure your own schedule.", 403)
    db.execute(
        text("""INSERT INTO schedule_exceptions (clinic_id, doctor_user_id, local_date, window_start, window_end, exception_type, reason)
        VALUES (:cid,:did,:day,:start,:end,:type,:reason)"""),
        {
            "cid": actor.clinic_id,
            "did": doctor_id,
            "day": body.local_date,
            "start": body.window_start,
            "end": body.window_end,
            "type": body.exception_type,
            "reason": body.reason,
        },
    )
    return {"status": "created"}


@router.post("/appointments", response_model=AppointmentResponse, status_code=201)
def create_appointment(
    body: AppointmentCreateRequest,
    request: Request,
    actor: AuthenticatedActor = Depends(require_roles("PATIENT", "DOCTOR")),
    db: Session = Depends(get_db),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> AppointmentResponse:
    _assert_patient_access(db, actor, body.patient_id)
    if body.local_date < datetime.now(KATHMANDU).date():
        raise AppError("PAST_DATE", "Appointments cannot be booked in the past.", 422)
    if idempotency_key:
        prior = (
            db.execute(
                text("SELECT * FROM appointments WHERE clinic_id=:cid AND idempotency_key=:key"),
                {"cid": actor.clinic_id, "key": idempotency_key[:128]},
            )
            .mappings()
            .first()
        )
        if prior:
            return _appointment_response(prior)
    service = _service(db, body.service_id, actor.clinic_id)
    ends_at = _assert_slot(
        db,
        actor.clinic_id,
        body.doctor_user_id,
        body.local_date,
        body.starts_at,
        service["duration_minutes"],
    )
    appointment_id = uuid.uuid4()
    try:
        row = (
            db.execute(
                text("""INSERT INTO appointments (id, clinic_id, patient_id, booked_by_user_id, doctor_user_id, service_id, local_date, starts_at, ends_at, status, booking_channel, visit_reason, idempotency_key)
            VALUES (:id,:cid,:pid,:booked,:did,:sid,:day,:start,:end,'BOOKED',:channel,:reason,:key)
            RETURNING id, patient_id, doctor_user_id, service_id, local_date, starts_at, ends_at, status, booking_channel, visit_reason, created_at"""),
                {
                    "id": appointment_id,
                    "cid": actor.clinic_id,
                    "pid": body.patient_id,
                    "booked": actor.user_id,
                    "did": body.doctor_user_id,
                    "sid": body.service_id,
                    "day": body.local_date,
                    "start": body.starts_at,
                    "end": ends_at,
                    "channel": "DOCTOR" if "DOCTOR" in actor.roles else "ONLINE",
                    "reason": body.visit_reason,
                    "key": idempotency_key[:128] if idempotency_key else None,
                },
            )
            .mappings()
            .one()
        )
    except IntegrityError as exc:
        raise AppError(
            "SLOT_UNAVAILABLE", "That appointment slot is no longer available.", 409
        ) from exc
    db.execute(
        text(
            "INSERT INTO appointment_status_history (appointment_id, to_status, actor_user_id) VALUES (:aid,'BOOKED',:uid)"
        ),
        {"aid": appointment_id, "uid": actor.user_id},
    )
    _notify_patient(
        db,
        actor.clinic_id,
        body.patient_id,
        "APPOINTMENT_BOOKED",
        appointment_id,
        "Your appointment was booked.",
    )
    record_audit_log(
        db,
        action="APPOINTMENT_CREATED",
        resource_type="appointments",
        resource_id=str(appointment_id),
        outcome="SUCCESS",
        clinic_id=actor.clinic_id,
        actor_user_id=actor.user_id,
    )
    return _appointment_response(row)


@router.get("/appointments", response_model=list[AppointmentResponse])
def list_appointments(
    actor: AuthenticatedActor = Depends(require_roles("PATIENT", "DOCTOR")),
    db: Session = Depends(get_db),
    local_date: date | None = Query(default=None),
) -> list[AppointmentResponse]:
    rows = (
        db.execute(
            text(
                """SELECT a.id, a.patient_id, a.doctor_user_id, a.service_id, a.local_date,
                a.starts_at, a.ends_at, a.status, a.booking_channel, a.visit_reason, a.created_at
                FROM appointments a
                WHERE a.clinic_id=:cid
                  AND (:uid IS NULL OR EXISTS (
                      SELECT 1 FROM user_patient_links l
                      WHERE l.patient_id=a.patient_id AND l.user_id=:uid AND l.is_active
                  ))
                  AND (:day IS NULL OR a.local_date=:day)
                ORDER BY a.starts_at DESC LIMIT 100"""
            ),
            {
                "cid": actor.clinic_id,
                "uid": None if "DOCTOR" in actor.roles else actor.user_id,
                "day": local_date,
            },
        )
        .mappings()
        .all()
    )
    return [_appointment_response(row) for row in rows]


@router.post("/appointments/{appointment_id}/cancel", response_model=AppointmentResponse)
def cancel_appointment(
    appointment_id: uuid.UUID,
    actor: AuthenticatedActor = Depends(require_roles("PATIENT", "DOCTOR")),
    db: Session = Depends(get_db),
) -> AppointmentResponse:
    row = (
        db.execute(
            text("SELECT * FROM appointments WHERE id=:id AND clinic_id=:cid FOR UPDATE"),
            {"id": appointment_id, "cid": actor.clinic_id},
        )
        .mappings()
        .first()
    )
    if not row:
        raise AppError("APPOINTMENT_NOT_FOUND", "Appointment not found.", 404)
    _assert_patient_access(db, actor, row["patient_id"])
    if row["status"] in ("CANCELLED", "COMPLETED", "IN_CONSULTATION"):
        raise AppError("INVALID_STATE", "This appointment cannot be cancelled.", 409)
    updated = (
        db.execute(
            text(
                "UPDATE appointments SET status='CANCELLED', cancelled_at=TIMEZONE('utc',NOW()), cancelled_by_user_id=:uid, updated_at=TIMEZONE('utc',NOW()), version=version+1 WHERE id=:id RETURNING id,patient_id,doctor_user_id,service_id,local_date,starts_at,ends_at,status,booking_channel,visit_reason,created_at"
            ),
            {"id": appointment_id, "uid": actor.user_id},
        )
        .mappings()
        .one()
    )
    db.execute(
        text(
            "INSERT INTO appointment_status_history (appointment_id, from_status, to_status, actor_user_id) VALUES (:aid,:old,'CANCELLED',:uid)"
        ),
        {"aid": appointment_id, "old": row["status"], "uid": actor.user_id},
    )
    _notify_patient(
        db,
        actor.clinic_id,
        row["patient_id"],
        "APPOINTMENT_CANCELLED",
        appointment_id,
        "Your appointment was cancelled.",
    )
    return _appointment_response(updated)


@router.post("/appointments/{appointment_id}/reschedule", response_model=AppointmentResponse)
def reschedule_appointment(
    appointment_id: uuid.UUID,
    body: AppointmentRescheduleRequest,
    actor: AuthenticatedActor = Depends(require_roles("PATIENT", "DOCTOR")),
    db: Session = Depends(get_db),
) -> AppointmentResponse:
    row = (
        db.execute(
            text("SELECT * FROM appointments WHERE id=:id AND clinic_id=:cid FOR UPDATE"),
            {"id": appointment_id, "cid": actor.clinic_id},
        )
        .mappings()
        .first()
    )
    if not row:
        raise AppError("APPOINTMENT_NOT_FOUND", "Appointment not found.", 404)
    _assert_patient_access(db, actor, row["patient_id"])
    if row["status"] not in ("BOOKED", "CONFIRMED"):
        raise AppError("INVALID_STATE", "Only booked appointments can be rescheduled.", 409)
    service = _service(db, row["service_id"], actor.clinic_id)
    ends_at = _assert_slot(
        db,
        actor.clinic_id,
        row["doctor_user_id"],
        body.local_date,
        body.starts_at,
        service["duration_minutes"],
    )
    updated = (
        db.execute(
            text(
                "UPDATE appointments SET local_date=:day, starts_at=:start, ends_at=:end, version=version+1, updated_at=TIMEZONE('utc',NOW()) WHERE id=:id RETURNING id,patient_id,doctor_user_id,service_id,local_date,starts_at,ends_at,status,booking_channel,visit_reason,created_at"
            ),
            {"id": appointment_id, "day": body.local_date, "start": body.starts_at, "end": ends_at},
        )
        .mappings()
        .one()
    )
    db.execute(
        text("""
        INSERT INTO appointment_status_history (appointment_id, from_status, to_status, actor_user_id, reason)
        VALUES (:aid, :old, :new, :uid, :reason)
    """),
        {
            "aid": appointment_id,
            "old": row["status"],
            "new": row["status"],
            "uid": actor.user_id,
            "reason": body.reason,
        },
    )
    _notify_patient(
        db,
        actor.clinic_id,
        row["patient_id"],
        "APPOINTMENT_RESCHEDULED",
        appointment_id,
        "Your appointment was rescheduled.",
    )
    return _appointment_response(updated)


@router.post("/appointments/{appointment_id}/check-in", response_model=QueueResponse)
def check_in(
    appointment_id: uuid.UUID,
    actor: AuthenticatedActor = Depends(require_roles("DOCTOR")),
    db: Session = Depends(get_db),
) -> QueueResponse:
    _doctor(actor)
    appointment = (
        db.execute(
            text("SELECT * FROM appointments WHERE id=:id AND clinic_id=:cid FOR UPDATE"),
            {"id": appointment_id, "cid": actor.clinic_id},
        )
        .mappings()
        .first()
    )
    if not appointment:
        raise AppError("APPOINTMENT_NOT_FOUND", "Appointment not found.", 404)
    if appointment["status"] not in ("BOOKED", "CONFIRMED"):
        existing = (
            db.execute(
                text("SELECT * FROM queue_entries WHERE appointment_id=:id"), {"id": appointment_id}
            )
            .mappings()
            .first()
        )
        if existing:
            return QueueResponse(**dict(existing), estimated_wait_min=None, estimated_wait_max=None)
        raise AppError("INVALID_STATE", "This appointment cannot be checked in.", 409)
    db.execute(
        text(
            "INSERT INTO queue_counters (clinic_id, local_date) VALUES (:cid,:day) ON CONFLICT DO NOTHING"
        ),
        {"cid": actor.clinic_id, "day": appointment["local_date"]},
    )
    counter = (
        db.execute(
            text(
                "SELECT prefix,next_number FROM queue_counters WHERE clinic_id=:cid AND local_date=:day FOR UPDATE"
            ),
            {"cid": actor.clinic_id, "day": appointment["local_date"]},
        )
        .mappings()
        .one()
    )
    number = counter["next_number"]
    db.execute(
        text(
            "UPDATE queue_counters SET next_number=next_number+1 WHERE clinic_id=:cid AND local_date=:day"
        ),
        {"cid": actor.clinic_id, "day": appointment["local_date"]},
    )
    label = f"{counter['prefix']}-{number:03d}"
    queue = (
        db.execute(
            text("""INSERT INTO queue_entries (clinic_id, appointment_id, patient_id, local_date, token_number, token_label)
        VALUES (:cid,:aid,:pid,:day,:number,:label)
        RETURNING id,appointment_id,patient_id,token_label,state,priority,checked_in_at"""),
            {
                "cid": actor.clinic_id,
                "aid": appointment_id,
                "pid": appointment["patient_id"],
                "day": appointment["local_date"],
                "number": number,
                "label": label,
            },
        )
        .mappings()
        .one()
    )
    db.execute(
        text("""
        INSERT INTO public_waiting_room_tokens (clinic_id, local_date, token_label, state, checked_in_at)
        VALUES (:cid, :day, :label, 'WAITING', :checked_in)
    """),
        {
            "cid": actor.clinic_id,
            "day": appointment["local_date"],
            "label": label,
            "checked_in": queue["checked_in_at"],
        },
    )
    db.execute(
        text(
            "UPDATE appointments SET status='WAITING', updated_at=TIMEZONE('utc',NOW()), version=version+1 WHERE id=:id"
        ),
        {"id": appointment_id},
    )
    db.execute(
        text(
            "INSERT INTO appointment_status_history (appointment_id, from_status, to_status, actor_user_id) VALUES (:aid,:old,'WAITING',:uid)"
        ),
        {"aid": appointment_id, "old": appointment["status"], "uid": actor.user_id},
    )
    _notify_patient(
        db,
        actor.clinic_id,
        appointment["patient_id"],
        "PATIENT_CHECKED_IN",
        appointment_id,
        "You have been checked in.",
    )
    return QueueResponse(**dict(queue), estimated_wait_min=0, estimated_wait_max=15)


@router.get("/queue/today", response_model=list[QueueResponse])
def queue_today(
    actor: AuthenticatedActor = Depends(require_roles("PATIENT", "DOCTOR")),
    db: Session = Depends(get_db),
    local_date: date | None = None,
) -> list[QueueResponse]:
    day = local_date or datetime.now(KATHMANDU).date()
    rows = (
        db.execute(
            text(
                """SELECT q.id, q.appointment_id, q.patient_id, q.token_label, q.state,
                q.priority, q.checked_in_at
                FROM queue_entries q
                WHERE q.clinic_id=:cid AND q.local_date=:day
                  AND (:uid IS NULL OR EXISTS (
                      SELECT 1 FROM user_patient_links l
                      WHERE l.patient_id=q.patient_id AND l.user_id=:uid AND l.is_active
                  ))
                ORDER BY q.priority DESC, q.checked_in_at, q.token_number LIMIT 100"""
            ),
            {
                "cid": actor.clinic_id,
                "day": day,
                "uid": None if "DOCTOR" in actor.roles else actor.user_id,
            },
        )
        .mappings()
        .all()
    )
    return [
        QueueResponse(**dict(row), estimated_wait_min=None, estimated_wait_max=None) for row in rows
    ]


def _queue_transition(
    queue_id: uuid.UUID, target: str, actor: AuthenticatedActor, db: Session
) -> QueueResponse:
    row = (
        db.execute(
            text("SELECT * FROM queue_entries WHERE id=:id AND clinic_id=:cid FOR UPDATE"),
            {"id": queue_id, "cid": actor.clinic_id},
        )
        .mappings()
        .first()
    )
    if not row:
        raise AppError("QUEUE_ENTRY_NOT_FOUND", "Queue entry not found.", 404)
    allowed = {
        "CALLED": ("WAITING", "SKIPPED"),
        "IN_CONSULTATION": ("CALLED",),
        "COMPLETED": ("IN_CONSULTATION",),
        "SKIPPED": ("WAITING", "CALLED"),
    }
    if row["state"] not in allowed.get(target, ()):
        raise AppError("INVALID_QUEUE_STATE", "That queue transition is not allowed.", 409)
    if (
        target == "IN_CONSULTATION"
        and db.execute(
            text(
                "SELECT 1 FROM queue_entries WHERE clinic_id=:cid AND local_date=:day AND state='IN_CONSULTATION' LIMIT 1"
            ),
            {"cid": actor.clinic_id, "day": row["local_date"]},
        ).first()
    ):
        raise AppError(
            "CONSULTATION_IN_PROGRESS", "The current consultation must finish first.", 409
        )
    update_sql = {
        "CALLED": """UPDATE queue_entries
            SET state=:state, version=version+1, updated_at=TIMEZONE('utc', NOW()),
                called_at=TIMEZONE('utc', NOW())
            WHERE id=:id
            RETURNING id, appointment_id, patient_id, token_label, state, priority, checked_in_at""",
        "IN_CONSULTATION": """UPDATE queue_entries
            SET state=:state, version=version+1, updated_at=TIMEZONE('utc', NOW()),
                consultation_started_at=TIMEZONE('utc', NOW())
            WHERE id=:id
            RETURNING id, appointment_id, patient_id, token_label, state, priority, checked_in_at""",
        "COMPLETED": """UPDATE queue_entries
            SET state=:state, version=version+1, updated_at=TIMEZONE('utc', NOW()),
                consultation_completed_at=TIMEZONE('utc', NOW())
            WHERE id=:id
            RETURNING id, appointment_id, patient_id, token_label, state, priority, checked_in_at""",
        "SKIPPED": """UPDATE queue_entries
            SET state=:state, version=version+1, updated_at=TIMEZONE('utc', NOW())
            WHERE id=:id
            RETURNING id, appointment_id, patient_id, token_label, state, priority, checked_in_at""",
    }[target]
    updated = db.execute(text(update_sql), {"state": target, "id": queue_id}).mappings().one()
    appointment_target = (
        "IN_CONSULTATION"
        if target == "IN_CONSULTATION"
        else "COMPLETED"
        if target == "COMPLETED"
        else "WAITING"
        if target == "SKIPPED"
        else None
    )
    if appointment_target:
        db.execute(
            text(
                "UPDATE appointments SET status=:status,updated_at=TIMEZONE('utc',NOW()),version=version+1 WHERE id=:id"
            ),
            {"status": appointment_target, "id": row["appointment_id"]},
        )
    if target in ("COMPLETED", "SKIPPED"):
        db.execute(
            text(
                "DELETE FROM public_waiting_room_tokens WHERE clinic_id=:cid AND local_date=:day AND token_label=:label"
            ),
            {"cid": actor.clinic_id, "day": row["local_date"], "label": row["token_label"]},
        )
    else:
        db.execute(
            text(
                "UPDATE public_waiting_room_tokens SET state=:state, updated_at=TIMEZONE('utc',NOW()) WHERE clinic_id=:cid AND local_date=:day AND token_label=:label"
            ),
            {
                "state": target,
                "cid": actor.clinic_id,
                "day": row["local_date"],
                "label": row["token_label"],
            },
        )
    if target == "CALLED":
        _notify_patient(
            db,
            actor.clinic_id,
            row["patient_id"],
            "PATIENT_CALLED",
            row["appointment_id"],
            "Your token has been called.",
        )
    return QueueResponse(**dict(updated), estimated_wait_min=None, estimated_wait_max=None)


@router.post("/queue/{queue_id}/{action}", response_model=QueueResponse)
def queue_action(
    queue_id: uuid.UUID,
    action: str,
    actor: AuthenticatedActor = Depends(require_roles("DOCTOR")),
    db: Session = Depends(get_db),
) -> QueueResponse:
    target = {
        "call": "CALLED",
        "start": "IN_CONSULTATION",
        "complete": "COMPLETED",
        "skip": "SKIPPED",
        "recall": "CALLED",
    }.get(action)
    if not target:
        raise AppError("UNKNOWN_QUEUE_ACTION", "Queue action is not supported.", 404)
    return _queue_transition(queue_id, target, actor, db)


@router.post("/urgent-requests", status_code=201)
def create_urgent_request(
    body: UrgentRequestCreate,
    actor: AuthenticatedActor = Depends(require_roles("PATIENT", "DOCTOR")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    appointment = (
        db.execute(
            text(
                "SELECT patient_id, clinic_id, status FROM appointments WHERE id=:id AND clinic_id=:cid"
            ),
            {"id": body.appointment_id, "cid": actor.clinic_id},
        )
        .mappings()
        .first()
    )
    if not appointment:
        raise AppError("APPOINTMENT_NOT_FOUND", "Appointment not found.", 404)
    _assert_patient_access(db, actor, appointment["patient_id"])
    if "DOCTOR" in actor.roles:
        raise AppError(
            "INVALID_ACTOR", "Urgent requests must be submitted by the patient account.", 403
        )
    row = (
        db.execute(
            text(
                "INSERT INTO urgent_requests (clinic_id,appointment_id,patient_id,requested_by_user_id,request_reason) VALUES (:cid,:aid,:pid,:uid,:reason) RETURNING id,status,requested_at"
            ),
            {
                "cid": actor.clinic_id,
                "aid": body.appointment_id,
                "pid": appointment["patient_id"],
                "uid": actor.user_id,
                "reason": body.request_reason,
            },
        )
        .mappings()
        .one()
    )
    return dict(row)


@router.post("/urgent-requests/{request_id}/{decision}")
def decide_urgent_request(
    request_id: uuid.UUID,
    decision: str,
    actor: AuthenticatedActor = Depends(require_roles("DOCTOR")),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    if decision not in ("approve", "reject"):
        raise AppError("INVALID_DECISION", "Urgent request decision is invalid.", 422)
    status = "APPROVED" if decision == "approve" else "REJECTED"
    row = (
        db.execute(
            text("SELECT * FROM urgent_requests WHERE id=:id AND clinic_id=:cid FOR UPDATE"),
            {"id": request_id, "cid": actor.clinic_id},
        )
        .mappings()
        .first()
    )
    if not row or row["status"] != "PENDING":
        raise AppError("URGENT_REQUEST_NOT_FOUND", "Pending urgent request not found.", 404)
    db.execute(
        text(
            "UPDATE urgent_requests SET status=:status,reviewed_by_user_id=:uid,decided_at=TIMEZONE('utc',NOW()),updated_at=TIMEZONE('utc',NOW()) WHERE id=:id"
        ),
        {"status": status, "uid": actor.user_id, "id": request_id},
    )
    if status == "APPROVED":
        db.execute(
            text(
                "UPDATE queue_entries SET priority=100,version=version+1,updated_at=TIMEZONE('utc',NOW()) WHERE appointment_id=:aid AND state IN ('WAITING','CALLED')"
            ),
            {"aid": row["appointment_id"]},
        )
    record_audit_log(
        db,
        action=f"URGENT_REQUEST_{status}",
        resource_type="urgent_requests",
        resource_id=str(request_id),
        outcome="SUCCESS",
        clinic_id=actor.clinic_id,
        actor_user_id=actor.user_id,
    )
    return {"status": status}


@router.get("/notifications", response_model=list[NotificationResponse])
def list_notifications(
    actor: AuthenticatedActor = Depends(require_roles("PATIENT", "DOCTOR")),
    db: Session = Depends(get_db),
) -> list[NotificationResponse]:
    rows = (
        db.execute(
            text(
                "SELECT id,event_type,resource_type,resource_id,payload,read_at,created_at FROM notifications WHERE recipient_user_id=:uid ORDER BY created_at DESC LIMIT 50"
            ),
            {"uid": actor.user_id},
        )
        .mappings()
        .all()
    )
    return [NotificationResponse(**dict(row)) for row in rows]


@router.post("/notifications/{notification_id}/read")
def mark_notification_read(
    notification_id: uuid.UUID,
    actor: AuthenticatedActor = Depends(require_roles("PATIENT", "DOCTOR")),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    db.execute(
        text(
            "UPDATE notifications SET read_at=COALESCE(read_at,TIMEZONE('utc',NOW())) WHERE id=:id AND recipient_user_id=:uid"
        ),
        {"id": notification_id, "uid": actor.user_id},
    )
    return {"status": "ok"}
