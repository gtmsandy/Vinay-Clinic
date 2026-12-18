"""Strict Pydantic v2 request/response DTOs for Phase 1 endpoints."""

import uuid
from datetime import date, datetime, time
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class HealthResponse(BaseModel):
    status: Literal["ok", "ready"]


class PublicClinicResponse(BaseModel):
    clinic_id: uuid.UUID
    name: str
    timezone: str
    currency: str
    emergency_notice_en: str
    emergency_notice_ne: str
    operating_hours_summary: dict[str, object]
    feature_flags: dict[str, bool]
    public_display_name: str | None = None
    public_doctor_name: str | None = None
    public_doctor_qualification: str | None = None
    public_doctor_registration: str | None = None
    public_doctor_designation: str | None = None
    public_address: str | None = None
    public_address_is_provisional: bool = True
    dda_number: str | None = None
    pan_number: str | None = None
    public_phone_display: str | None = None


class AuthMeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: uuid.UUID
    clinic_id: uuid.UUID
    roles: list[str]
    full_name: str
    preferred_language: Literal["en", "ne"]
    mfa_verified: bool
    mfa_required: bool


class PatientRegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    phone: str
    password: str = Field(min_length=12, max_length=128)
    full_name: str = Field(min_length=2, max_length=200)
    preferred_language: Literal["en", "ne"] = "en"


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    identifier: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=128)
    mfa_code: str | None = Field(default=None, min_length=6, max_length=8)


class MfaEnrollResponse(BaseModel):
    secret: str
    otpauth_uri: str


class MfaVerifyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str = Field(min_length=6, max_length=8)


class UpdateLanguageRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    preferred_language: Literal["en", "ne"]


class PatientSummaryResponse(BaseModel):
    id: uuid.UUID
    clinic_id: uuid.UUID
    patient_code: str
    full_name: str
    preferred_language: str
    relationship_type: str
    access_level: str


class DoctorWorkspaceSummaryResponse(BaseModel):
    clinic_name: str
    timezone: str
    currency: str
    roles: list[str]
    implemented_modules: list[str]
    pending_modules: list[str]
    feature_flags: dict[str, bool]


class AuditLogItemResponse(BaseModel):
    id: uuid.UUID
    action: str
    resource_type: str
    resource_id: str | None
    outcome: str
    correlation_id: str | None
    created_at: datetime


class AuditLogPageResponse(BaseModel):
    items: list[AuditLogItemResponse]
    total: int = Field(ge=0)
    page: int = Field(ge=1)
    page_size: int = Field(ge=1, le=100)


class GrantRoleRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    target_user_id: uuid.UUID
    role_name: Literal["PATIENT", "DOCTOR", "SUPER_ADMIN"]


class PatientProfileRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: str = Field(min_length=2, max_length=200)
    date_of_birth: date | None = None
    age_years: int | None = Field(default=None, ge=0, le=130)
    gender: str | None = Field(default=None, max_length=32)
    phone: str | None = Field(default=None, max_length=20)
    address: str | None = Field(default=None, max_length=1000)
    preferred_language: Literal["en", "ne"] = "en"
    emergency_contact_name: str | None = Field(default=None, max_length=200)
    emergency_contact_phone: str | None = Field(default=None, max_length=20)


class PatientDirectoryItem(PatientSummaryResponse):
    registration_date: datetime
    last_appointment_at: datetime | None = None
    upcoming_appointment_at: datetime | None = None
    is_active: bool


class ServiceResponse(BaseModel):
    id: uuid.UUID
    service_key: str
    name_en: str
    name_ne: str
    description: str | None
    duration_minutes: int
    is_active: bool


class DoctorDirectoryItem(BaseModel):
    user_id: uuid.UUID
    display_name: str


class ServiceCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    service_key: str = Field(min_length=2, max_length=64, pattern=r"^[a-z0-9_]+$")
    name_en: str = Field(min_length=2, max_length=160)
    name_ne: str = Field(min_length=2, max_length=160)
    description: str | None = Field(default=None, max_length=500)
    duration_minutes: int = Field(default=30, ge=5, le=240)


class HoursRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    day_of_week: int = Field(ge=0, le=6)
    window_start: time
    window_end: time


class AvailabilityRequest(HoursRequest):
    doctor_user_id: uuid.UUID | None = None
    slot_duration_minutes: int = Field(default=30, ge=5, le=240)
    effective_from: date | None = None
    effective_until: date | None = None


class ScheduleExceptionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    local_date: date
    exception_type: Literal["HOLIDAY", "LEAVE", "BLOCKED", "EXTENDED"]
    window_start: time | None = None
    window_end: time | None = None
    doctor_user_id: uuid.UUID | None = None
    reason: str | None = Field(default=None, max_length=255)


class AppointmentCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    patient_id: uuid.UUID
    service_id: uuid.UUID
    doctor_user_id: uuid.UUID
    local_date: date
    starts_at: datetime
    visit_reason: str | None = Field(default=None, max_length=500)


class AppointmentResponse(BaseModel):
    id: uuid.UUID
    patient_id: uuid.UUID
    doctor_user_id: uuid.UUID
    service_id: uuid.UUID
    local_date: date
    starts_at: datetime
    ends_at: datetime
    status: str
    booking_channel: str
    visit_reason: str | None
    created_at: datetime


class AppointmentRescheduleRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    starts_at: datetime
    local_date: date
    reason: str | None = Field(default=None, max_length=255)


class QueueResponse(BaseModel):
    id: uuid.UUID
    appointment_id: uuid.UUID
    patient_id: uuid.UUID
    token_label: str
    state: str
    priority: int
    checked_in_at: datetime
    estimated_wait_min: int | None = None
    estimated_wait_max: int | None = None


class UrgentRequestCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    appointment_id: uuid.UUID
    request_reason: str = Field(min_length=3, max_length=500)


class NotificationResponse(BaseModel):
    id: uuid.UUID
    event_type: str
    resource_type: str | None
    resource_id: uuid.UUID | None
    payload: dict[str, object]
    read_at: datetime | None
    created_at: datetime
