"""Clinic, settings, and feature flag ORM models."""

import uuid

from sqlalchemy import Boolean, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Clinic(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Registered Ayurvedic clinic location."""

    __tablename__ = "clinics"

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    registration_number: Mapped[str | None] = mapped_column(String(100), nullable=True)
    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    phone_e164: Mapped[str | None] = mapped_column(String(20), nullable=True)
    timezone: Mapped[str] = mapped_column(String(64), default="Asia/Kathmandu", nullable=False)
    currency: Mapped[str] = mapped_column(String(8), default="NPR", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    settings: Mapped["ClinicSetting | None"] = relationship(
        back_populates="clinic",
        uselist=False,
    )
    feature_flags: Mapped[list["FeatureFlag"]] = relationship(back_populates="clinic")


class ClinicSetting(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Clinic-level operational and security configuration."""

    __tablename__ = "clinic_settings"

    clinic_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("clinics.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    default_language: Mapped[str] = mapped_column(String(8), default="en", nullable=False)
    supported_languages: Mapped[list[str]] = mapped_column(
        JSONB,
        default=lambda: ["en", "ne"],
        nullable=False,
    )
    emergency_notice_en: Mapped[str] = mapped_column(
        Text,
        default=(
            "Vinay is an outpatient clinic portal and is NOT an emergency medical service. "
            "For life-threatening symptoms, seek immediate emergency hospital care."
        ),
        nullable=False,
    )
    emergency_notice_ne: Mapped[str] = mapped_column(
        Text,
        default=(
            "विनय एक बाह्य रोगी क्लिनिक पोर्टल हो र यो आकस्मिक चिकित्सा सेवा होइन। "
            "प्राणघातक लक्षण देखिएमा तुरुन्त नजिकको आकस्मिक अस्पतालमा जानुहोस्।"
        ),
        nullable=False,
    )
    operating_hours_summary: Mapped[dict[str, object]] = mapped_column(
        JSONB,
        default=dict,
        nullable=False,
    )

    clinic: Mapped[Clinic] = relationship(back_populates="settings")


class FeatureFlag(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Feature toggles for optional modules (Panchakarma, Pharmacy, Calls, Online Pay)."""

    __tablename__ = "feature_flags"
    __table_args__ = (
        UniqueConstraint("clinic_id", "flag_key", name="uq_feature_flags_clinic_key"),
    )

    clinic_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("clinics.id", ondelete="CASCADE"),
        nullable=False,
    )
    flag_key: Mapped[str] = mapped_column(String(80), nullable=False)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)

    clinic: Mapped[Clinic] = relationship(back_populates="feature_flags")
