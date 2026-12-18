"""PostgreSQL integration checks for the native-auth schema and runtime role."""

import os
import uuid

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ProgrammingError


def _pg_available() -> bool:
    url = os.getenv("DATABASE_URL", "")
    if not url or "REPLACE_WITH" in url or make_url(url).database != "vinay_clinic_test":
        return False
    try:
        engine = create_engine(url)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        engine.dispose()
        return True
    except Exception:
        return False


pytestmark = pytest.mark.skipif(
    not _pg_available(), reason="PostgreSQL test database is not configured or unavailable."
)


def test_native_auth_schema_is_migrated_and_runtime_is_restricted() -> None:
    engine = create_engine(os.environ["DATABASE_URL"])
    migrator = create_engine(os.environ["DATABASE_MIGRATOR_URL"])
    with migrator.connect() as conn:
        revision = conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
        assert revision == "0013_seed_public_metadata"
        tables = set(
            conn.execute(
                text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
            ).scalars()
        )
        assert {"auth_sessions", "mfa_enrollments", "recovery_codes"} <= tables
    with engine.connect() as conn:
        role_info = (
            conn.execute(
                text(
                    """SELECT rolsuper, rolbypassrls, rolcreatedb, rolcreaterole
                FROM pg_roles WHERE rolname = current_user"""
                )
            )
            .mappings()
            .one()
        )
        assert not any(role_info.values())
    engine.dispose()
    migrator.dispose()


def test_runtime_rls_isolates_patients_and_rejects_role_escalation() -> None:
    runtime = create_engine(os.environ["DATABASE_URL"])
    migrator = create_engine(os.environ["DATABASE_MIGRATOR_URL"])
    user_ids: list[uuid.UUID] = []
    try:
        with migrator.begin() as conn:
            created = []
            for suffix in (uuid.uuid4().hex[:10], uuid.uuid4().hex[:10]):
                row = (
                    conn.execute(
                        text(
                            "SELECT user_id, patient_id FROM native_register_patient(:clinic, :phone, :name, 'en', :password, :code)"
                        ),
                        {
                            "clinic": "00000000-0000-4000-8000-000000000001",
                            "phone": f"+97798{suffix}",
                            "name": f"RLS Test {suffix}",
                            "password": "test-only-hash",
                            "code": f"RLS-{suffix}",
                        },
                    )
                    .mappings()
                    .one()
                )
                created.append(row)
                user_ids.append(row["user_id"])
        with runtime.connect() as conn:
            conn.execute(
                text("SELECT set_config('app.current_user_id', :uid, true)"),
                {"uid": str(user_ids[0])},
            )
            visible = conn.execute(text("SELECT user_id FROM user_patient_links")).scalars().all()
            assert visible == [user_ids[0]]
            with pytest.raises(ProgrammingError):
                conn.execute(
                    text(
                        "INSERT INTO user_roles (id, user_id, role_id, clinic_id) "
                        "SELECT gen_random_uuid(), :uid, id, clinic_id FROM roles "
                        "WHERE name = 'DOCTOR' LIMIT 1"
                    ),
                    {
                        "uid": user_ids[0],
                    },
                )
    finally:
        with migrator.begin() as conn:
            conn.execute(text("DELETE FROM users WHERE id = ANY(:ids)"), {"ids": user_ids})
        migrator.dispose()
        runtime.dispose()


def test_runtime_can_read_only_the_public_projection() -> None:
    runtime = create_engine(os.environ["DATABASE_URL"])
    try:
        with runtime.connect() as conn:
            assert (
                conn.execute(text("SELECT count(*) FROM public_waiting_room_tokens")).scalar_one()
                >= 0
            )
            assert conn.execute(text("SELECT patient_id FROM queue_entries LIMIT 1")).all() == []
    finally:
        runtime.dispose()
