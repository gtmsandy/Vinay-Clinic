from datetime import UTC, datetime

from app.core.config import Settings
from app.core.errors import AppError
from app.security.native import (
    decrypt_totp_secret,
    encrypt_totp_secret,
    hash_password,
    hash_token,
    new_session_token,
    new_totp_secret,
    session_expiry,
    verify_csrf,
    verify_password,
    verify_totp,
)
from pyotp.totp import TOTP


def test_passwords_are_argon2id_and_never_verify_plaintext() -> None:
    password_hash = hash_password("correct horse battery staple")
    assert password_hash.startswith("$argon2id$")
    assert verify_password(password_hash, "correct horse battery staple")
    assert not verify_password(password_hash, "wrong password")


def test_session_tokens_are_opaque_and_only_hashes_are_stored() -> None:
    raw, stored_hash = new_session_token()
    assert raw != stored_hash
    assert stored_hash == hash_token(raw)


def test_csrf_is_double_submit_protected() -> None:
    verify_csrf("csrf", "csrf")
    try:
        verify_csrf("csrf", "other")
    except AppError as exc:
        assert exc.code == "CSRF_FAILED"
    else:
        raise AssertionError("mismatched CSRF token was accepted")


def test_totp_secret_is_encrypted_and_codes_are_strictly_valid() -> None:
    settings = Settings(mfa_encryption_key="local-test-key-that-is-long-enough")
    secret = new_totp_secret()
    encrypted = encrypt_totp_secret(secret, settings)
    assert encrypted != secret
    assert decrypt_totp_secret(encrypted, settings) == secret
    assert verify_totp(secret, TOTP(secret).now())
    assert not verify_totp(secret, "000000")


def test_session_expiry_is_utc() -> None:
    expiry = session_expiry(Settings())
    assert expiry.tzinfo == UTC
    assert expiry > datetime.now(UTC)
