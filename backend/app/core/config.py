"""Application configuration with strict production startup validation."""

import json
from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings loaded from environment variables or backend/.env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    environment: Literal["development", "testing", "staging", "production"] = "development"
    app_name: str = "Vinay Clinic API"
    api_v1_prefix: str = "/api/v1"
    default_timezone: str = "Asia/Kathmandu"
    default_currency: str = "NPR"

    # Database
    database_url: str = Field(
        default="postgresql+psycopg://vinay_app:REPLACE_WITH_APP_PASSWORD@localhost:5432/vinay_clinic_dev"
    )
    database_migrator_url: str = Field(
        default="postgresql+psycopg://vinay_migrator:REPLACE_WITH_MIGRATOR_PASSWORD@localhost:5432/vinay_clinic_dev"
    )
    db_pool_size: int = Field(default=3, ge=1, le=50)
    db_max_overflow: int = Field(default=2, ge=0, le=50)

    # HTTP / Security
    cors_allowed_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3000"])
    max_request_body_bytes: int = Field(default=10 * 1024 * 1024, ge=1024, le=52_428_800)
    enable_api_docs: bool = True
    rate_limit_backend: Literal["memory", "postgres"] = "memory"

    # Native authentication
    session_ttl_hours: int = Field(default=12, ge=1, le=720)
    secure_cookies: bool = False
    csrf_secret: str = ""
    mfa_encryption_key: str = ""
    require_privileged_mfa: bool = True

    # Nepal SMS Adapter
    nepal_sms_provider: Literal["disabled", "sparrow", "aakash"] = "disabled"
    nepal_sms_api_token: str = ""
    nepal_sms_sender_id: str = "VinayClinic"

    # Private Storage
    storage_backend: Literal["local", "s3"] = "local"
    private_storage_dir: str = r"C:\vinay_private_storage"
    max_upload_bytes: int = Field(default=10 * 1024 * 1024, ge=1024)

    # Feature Flags
    feature_panchakarma: bool = False
    feature_pharmacy_inventory: bool = False
    feature_livekit_calls: bool = False
    feature_online_payments: bool = False

    @field_validator("cors_allowed_origins", mode="before")
    @classmethod
    def _parse_cors(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            if value.lstrip().startswith("["):
                parsed = json.loads(value)
                if not isinstance(parsed, list) or not all(
                    isinstance(item, str) for item in parsed
                ):
                    raise ValueError("CORS_ALLOWED_ORIGINS must be a JSON list of strings.")
                return [origin.strip() for origin in parsed if origin.strip()]
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @model_validator(mode="after")
    def _validate_security_posture(self) -> "Settings":
        if self.environment in ("staging", "production"):
            if not self.require_privileged_mfa:
                raise ValueError("REQUIRE_PRIVILEGED_MFA must be true in staging/prod.")
            if "*" in self.cors_allowed_origins:
                raise ValueError("Wildcard CORS origins are forbidden in staging/prod.")
            if len(self.mfa_encryption_key) < 32:
                raise ValueError(
                    "MFA_ENCRYPTION_KEY must be at least 32 characters in staging/prod."
                )
            if len(self.csrf_secret) < 32:
                raise ValueError("CSRF_SECRET must be at least 32 characters in staging/prod.")
            if "vinay_migrator" in self.database_url or "postgres:" in self.database_url:
                raise ValueError("Runtime DATABASE_URL must use restricted vinay_app role.")

        if self.environment == "production":
            if self.enable_api_docs:
                raise ValueError("ENABLE_API_DOCS must be false in production.")
            if self.storage_backend != "s3":
                raise ValueError("STORAGE_BACKEND must be 's3' in production.")
            if self.rate_limit_backend != "postgres":
                raise ValueError("RATE_LIMIT_BACKEND must be 'postgres' in multi-process prod.")

        if self.nepal_sms_provider != "disabled" and not self.nepal_sms_api_token:
            raise ValueError("NEPAL_SMS_API_TOKEN is required when NEPAL_SMS_PROVIDER is enabled.")

        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
