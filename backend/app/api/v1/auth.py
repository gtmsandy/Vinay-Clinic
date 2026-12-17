"""Native password, cookie-session, and TOTP authentication endpoints."""

import secrets
import uuid

from fastapi import APIRouter, Cookie, Depends, Header, Request, Response
from pyotp.totp import TOTP
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.core.rate_limit import enforce_rate_limit
from app.db.session import get_db
from app.schemas.common import (
    AuthMeResponse,
    LoginRequest,
    MfaEnrollResponse,
    MfaVerifyRequest,
    PatientRegisterRequest,
    UpdateLanguageRequest,
)
from app.security.native import (
    CSRF_COOKIE,
    SESSION_COOKIE,
    decrypt_totp_secret,
    encrypt_totp_secret,
    hash_password,
    hash_token,
    new_csrf_token,
    new_session_token,
    new_totp_secret,
    session_expiry,
    verify_csrf,
    verify_password,
    verify_totp,
)
from app.security.phone import normalize_nepal_phone
from app.security.rbac import (
    DEFAULT_CLINIC_UUID,
    AuthenticatedActor,
    get_current_actor,
    get_current_actor_for_mfa_setup,
    record_audit_log,
)

router = APIRouter(prefix="/auth", tags=["auth"])


def _set_session(
    response: Response, db: Session, user_id: uuid.UUID, settings: Settings, *, mfa_verified: bool
) -> None:
    raw_token, token_hash = new_session_token()
    csrf_token = new_csrf_token()
    db.execute(
        text("SELECT native_create_session(:uid, :token_hash, :csrf, :mfa, :expires_at)"),
        {
            "uid": user_id,
            "token_hash": token_hash,
            "csrf": csrf_token,
            "mfa": mfa_verified,
            "expires_at": session_expiry(settings),
        },
    )
    response.set_cookie(
        SESSION_COOKIE,
        raw_token,
        httponly=True,
        secure=settings.secure_cookies,
        samesite="lax",
        max_age=settings.session_ttl_hours * 3600,
        path="/",
    )
    response.set_cookie(
        CSRF_COOKIE,
        csrf_token,
        httponly=False,
        secure=settings.secure_cookies,
        samesite="lax",
        max_age=settings.session_ttl_hours * 3600,
        path="/",
    )


@router.post("/patient/register", status_code=201)
def register_patient(
    body: PatientRegisterRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AuthMeResponse:
    enforce_rate_limit(request, "otp", backend=settings.rate_limit_backend, db=db)
    phone = normalize_nepal_phone(body.phone)
    password_hash = hash_password(body.password)
    existing = db.execute(
        text("SELECT 1 FROM native_login_lookup(:identifier)"), {"identifier": phone}
    ).first()
    if existing:
        raise AppError("REGISTRATION_UNAVAILABLE", "Registration could not be completed.", 409)
    user_id = db.execute(
        text(
            "SELECT user_id FROM native_register_patient(:clinic_id, :phone, :name, :lang, :password_hash, :code)"
        ),
        {
            "clinic_id": DEFAULT_CLINIC_UUID,
            "phone": phone,
            "name": body.full_name.strip(),
            "lang": body.preferred_language,
            "password_hash": password_hash,
            "code": f"PT-{secrets.token_hex(6).upper()}",
        },
    ).scalar_one()
    _set_session(response, db, user_id, settings, mfa_verified=False)
    record_audit_log(
        db,
        action="PATIENT_REGISTERED",
        resource_type="users",
        outcome="SUCCESS",
        clinic_id=DEFAULT_CLINIC_UUID,
        actor_user_id=user_id,
    )
    return AuthMeResponse(
        user_id=user_id,
        clinic_id=DEFAULT_CLINIC_UUID,
        roles=["PATIENT"],
        full_name=body.full_name.strip(),
        preferred_language=body.preferred_language,
        mfa_verified=False,
        mfa_required=False,
    )


@router.post("/login")
def login(
    body: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AuthMeResponse:
    enforce_rate_limit(request, "otp", backend=settings.rate_limit_backend, db=db)
    row = (
        db.execute(
            text("SELECT * FROM native_login_lookup(:identifier)"),
            {"identifier": body.identifier.strip()},
        )
        .mappings()
        .first()
    )
    if (
        row is None
        or not row["password_hash"]
        or not verify_password(row["password_hash"], body.password)
    ):
        raise AppError("INVALID_CREDENTIALS", "Invalid credentials.", 401)
    roles = frozenset(row["role_names"] or [])
    privileged = bool(roles & {"DOCTOR", "SUPER_ADMIN"})
    mfa_verified = not privileged
    if privileged:
        mfa = (
            db.execute(
                text("SELECT * FROM native_mfa_get(:uid)"),
                {"uid": row["user_id"]},
            )
            .mappings()
            .first()
        )
        if mfa and mfa["enabled"]:
            if not body.mfa_code or not verify_totp(
                decrypt_totp_secret(mfa["encrypted_secret"], settings), body.mfa_code
            ):
                raise AppError("INVALID_MFA", "Invalid authentication code.", 401)
            mfa_verified = True
    if not row["is_active"]:
        raise AppError("ACCOUNT_DISABLED", "This account is inactive.", 403)
    _set_session(response, db, row["user_id"], settings, mfa_verified=mfa_verified)
    record_audit_log(
        db,
        action="LOGIN_SUCCESS",
        resource_type="users",
        outcome="SUCCESS",
        clinic_id=row["clinic_id"],
        actor_user_id=row["user_id"],
    )
    return AuthMeResponse(
        user_id=row["user_id"],
        clinic_id=row["clinic_id"],
        roles=sorted(roles),
        full_name=row["full_name"],
        preferred_language=row["preferred_language"],
        mfa_verified=mfa_verified,
        mfa_required=privileged,
    )


@router.post("/logout")
def logout(
    response: Response,
    session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE),
    csrf_cookie: str | None = Cookie(default=None, alias=CSRF_COOKIE),
    csrf_header: str | None = Header(default=None, alias="X-CSRF-Token"),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    verify_csrf(csrf_cookie, csrf_header)
    if session_token:
        db.execute(
            text("SELECT native_revoke_session(:token_hash)"),
            {"token_hash": hash_token(session_token)},
        )
    response.delete_cookie(SESSION_COOKIE, path="/")
    response.delete_cookie(CSRF_COOKIE, path="/")
    return {"status": "ok"}


@router.post("/logout-all")
def logout_all(
    response: Response,
    actor: AuthenticatedActor = Depends(get_current_actor_for_mfa_setup),
    csrf_cookie: str | None = Cookie(default=None, alias=CSRF_COOKIE),
    csrf_header: str | None = Header(default=None, alias="X-CSRF-Token"),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    verify_csrf(csrf_cookie, csrf_header)
    db.execute(
        text("SELECT native_revoke_all_sessions(:uid)"),
        {"uid": actor.user_id},
    )
    response.delete_cookie(SESSION_COOKIE, path="/")
    response.delete_cookie(CSRF_COOKIE, path="/")
    return {"status": "ok"}


@router.post("/mfa/enroll", response_model=MfaEnrollResponse)
def enroll_mfa(
    response: Response,
    actor: AuthenticatedActor = Depends(get_current_actor_for_mfa_setup),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> MfaEnrollResponse:
    if not actor.roles & {"DOCTOR", "SUPER_ADMIN"}:
        raise AppError("FORBIDDEN", "Doctor access is required.", 403)
    if len(settings.mfa_encryption_key) < 32:
        raise AppError("MFA_NOT_CONFIGURED", "MFA encryption is not configured.", 503)
    secret = new_totp_secret()
    db.execute(
        text("SELECT native_mfa_upsert(:uid, :secret)"),
        {"uid": actor.user_id, "secret": encrypt_totp_secret(secret, settings)},
    )
    uri = TOTP(secret).provisioning_uri(name=str(actor.user_id), issuer_name="Vinay Clinic")
    return MfaEnrollResponse(secret=secret, otpauth_uri=uri)


@router.post("/mfa/verify")
def verify_mfa(
    body: MfaVerifyRequest,
    actor: AuthenticatedActor = Depends(get_current_actor_for_mfa_setup),
    session_token: str | None = Cookie(default=None, alias=SESSION_COOKIE),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict[str, str]:
    row = db.execute(
        text("SELECT encrypted_secret FROM native_mfa_get(:uid)"),
        {"uid": actor.user_id},
    ).scalar_one_or_none()
    if not row or not verify_totp(decrypt_totp_secret(row, settings), body.code):
        raise AppError("INVALID_MFA", "Invalid authentication code.", 401)
    db.execute(
        text("SELECT native_mfa_enable(:uid)"),
        {"uid": actor.user_id},
    )
    if session_token:
        db.execute(
            text("SELECT native_mark_session_mfa(:token_hash)"),
            {"token_hash": hash_token(session_token)},
        )
    return {"status": "enabled"}


@router.get("/me", response_model=AuthMeResponse)
def get_me(actor: AuthenticatedActor = Depends(get_current_actor)) -> AuthMeResponse:
    return AuthMeResponse(
        user_id=actor.user_id,
        clinic_id=actor.clinic_id,
        roles=sorted(actor.roles),
        full_name=actor.full_name,
        preferred_language="ne" if actor.preferred_language == "ne" else "en",
        mfa_verified=actor.mfa_verified,
        mfa_required=actor.mfa_required,
    )


@router.patch("/me/preferences", response_model=AuthMeResponse)
def update_preferences(
    body: UpdateLanguageRequest,
    actor: AuthenticatedActor = Depends(get_current_actor),
    db: Session = Depends(get_db),
) -> AuthMeResponse:
    db.execute(
        text("SELECT native_update_language(:uid, :lang)"),
        {"uid": actor.user_id, "lang": body.preferred_language},
    )
    return AuthMeResponse(
        user_id=actor.user_id,
        clinic_id=actor.clinic_id,
        roles=sorted(actor.roles),
        full_name=actor.full_name,
        preferred_language=body.preferred_language,
        mfa_verified=actor.mfa_verified,
        mfa_required=actor.mfa_required,
    )
