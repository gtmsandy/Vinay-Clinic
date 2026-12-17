"""Securely provision a native-authenticated doctor account."""

import argparse
import getpass
import uuid

from sqlalchemy import create_engine, text

from app.core.config import get_settings
from app.security.native import hash_password


def provision_doctor(
    *,
    username: str,
    email: str,
    full_name: str,
    password: str,
    clinic_slug: str = "vinay-main",
    grant_super_admin: bool = False,
) -> uuid.UUID:
    settings = get_settings()
    engine = create_engine(settings.database_migrator_url)
    with engine.begin() as conn:
        clinic_id = conn.execute(
            text("SELECT id FROM clinics WHERE slug = :slug"), {"slug": clinic_slug}
        ).scalar_one()
        if conn.execute(
            text(
                "SELECT 1 FROM users WHERE lower(username) = lower(:username) OR lower(email) = lower(:email)"
            ),
            {"username": username, "email": email},
        ).first():
            raise RuntimeError("A doctor with that username or email already exists.")
        user_id = uuid.uuid4()
        conn.execute(
            text("""
            INSERT INTO users (id, clinic_id, username, email, password_hash, full_name, preferred_language, is_active, mfa_required)
            VALUES (:id, :cid, :username, :email, :password_hash, :name, 'en', true, true)
        """),
            {
                "id": user_id,
                "cid": clinic_id,
                "username": username,
                "email": email,
                "password_hash": hash_password(password),
                "name": full_name,
            },
        )
        roles = ["DOCTOR"] + (["SUPER_ADMIN"] if grant_super_admin else [])
        for role_name in roles:
            role_id = conn.execute(
                text("SELECT id FROM roles WHERE name = :name"), {"name": role_name}
            ).scalar_one()
            conn.execute(
                text(
                    "INSERT INTO user_roles (id, user_id, role_id, clinic_id) VALUES (:id, :uid, :rid, :cid)"
                ),
                {"id": uuid.uuid4(), "uid": user_id, "rid": role_id, "cid": clinic_id},
            )
        conn.execute(
            text(
                "INSERT INTO doctor_profiles (id, user_id, clinic_id, display_name, is_active) VALUES (:id, :uid, :cid, :name, true)"
            ),
            {"id": uuid.uuid4(), "uid": user_id, "cid": clinic_id, "name": full_name},
        )
        conn.execute(
            text("""INSERT INTO audit_logs (id, clinic_id, actor_user_id, action, resource_type, resource_id, outcome, metadata_json)
            VALUES (:id, :cid, :uid, 'PROVISION_DOCTOR_CLI', 'users', :uid_text, 'SUCCESS', CAST(:meta AS jsonb))"""),
            {
                "id": uuid.uuid4(),
                "cid": clinic_id,
                "uid": user_id,
                "uid_text": str(user_id),
                "meta": '{"roles": ["DOCTOR"]}',
            },
        )
    return user_id


def main() -> None:
    parser = argparse.ArgumentParser(description="Provision a native-auth doctor account.")
    parser.add_argument("--username", required=True)
    parser.add_argument("--email", required=True)
    parser.add_argument("--full-name", required=True)
    parser.add_argument("--clinic-slug", default="vinay-main")
    parser.add_argument("--grant-super-admin", action="store_true")
    args = parser.parse_args()
    password = getpass.getpass("Doctor password (12+ characters): ")
    if password != getpass.getpass("Confirm doctor password: "):
        raise SystemExit("Passwords do not match.")
    print(
        f"Provisioned doctor user_id={provision_doctor(username=args.username, email=args.email, full_name=args.full_name, password=password, clinic_slug=args.clinic_slug, grant_super_admin=args.grant_super_admin)}"
    )


if __name__ == "__main__":
    main()
