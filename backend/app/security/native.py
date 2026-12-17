"""Application-managed password, session, CSRF, and TOTP primitives."""

import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta

import pyotp
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from pyotp.totp import TOTP

from app.core.config import Settings
from app.core.errors import AppError

PASSWORDS = PasswordHasher()
SESSION_COOKIE = "vinay_session"
CSRF_COOKIE = "vinay_csrf"


def hash_password(password: str) -> str:
    if len(password) < 12:
        raise AppError("WEAK_PASSWORD", "Password must be at least 12 characters.", 422)
    return PASSWORDS.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return PASSWORDS.verify(password_hash, password)
    except (InvalidHashError, VerificationError, VerifyMismatchError):
        return False


def new_session_token() -> tuple[str, str]:
    token = secrets.token_urlsafe(48)
    return token, hashlib.sha256(token.encode()).hexdigest()


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def new_csrf_token() -> str:
    return secrets.token_urlsafe(32)


def verify_csrf(cookie_value: str | None, header_value: str | None) -> None:
    if not cookie_value or not header_value or not hmac.compare_digest(cookie_value, header_value):
        raise AppError("CSRF_FAILED", "Request verification failed.", 403)


def encrypt_totp_secret(secret: str, settings: Settings) -> str:
    key = hashlib.sha256(settings.mfa_encryption_key.encode()).digest()
    nonce = secrets.token_bytes(12)
    return (nonce + AESGCM(key).encrypt(nonce, secret.encode(), None)).hex()


def decrypt_totp_secret(value: str, settings: Settings) -> str:
    try:
        raw = bytes.fromhex(value)
        nonce, ciphertext = raw[:12], raw[12:]
        key = hashlib.sha256(settings.mfa_encryption_key.encode()).digest()
        return AESGCM(key).decrypt(nonce, ciphertext, None).decode()
    except (ValueError, TypeError, UnicodeDecodeError) as exc:
        raise AppError("MFA_UNAVAILABLE", "MFA configuration is unavailable.", 503) from exc


def new_totp_secret() -> str:
    return pyotp.random_base32()


def verify_totp(secret: str, code: str) -> bool:
    return TOTP(secret).verify(code, valid_window=0)


def session_expiry(settings: Settings) -> datetime:
    return datetime.now(UTC) + timedelta(hours=settings.session_ttl_hours)
