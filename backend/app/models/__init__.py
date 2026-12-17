"""ORM model registry exported for Alembic autogenerate and application imports."""

from app.models.audit import AuditLog, RateLimitBucket, SecurityEvent
from app.models.clinic import Clinic, ClinicSetting, FeatureFlag
from app.models.identity import (
    ConsentRecord,
    DoctorProfile,
    Patient,
    Role,
    User,
    UserPatientLink,
    UserRole,
)

__all__ = [
    "AuditLog",
    "Clinic",
    "ClinicSetting",
    "ConsentRecord",
    "DoctorProfile",
    "FeatureFlag",
    "Patient",
    "RateLimitBucket",
    "Role",
    "SecurityEvent",
    "User",
    "UserPatientLink",
    "UserRole",
]
