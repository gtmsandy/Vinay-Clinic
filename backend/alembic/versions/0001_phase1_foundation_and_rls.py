"""Phase 1 foundation schema, role seeding, and PostgreSQL RLS policies.

Revision ID: 0001_phase1_foundation
Revises: None
Create Date: 2026-12-15
"""

import uuid
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001_phase1_foundation"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

DEFAULT_CLINIC_ID = uuid.UUID("00000000-0000-4000-8000-000000000001")
ROLE_PATIENT_ID = uuid.UUID("00000000-0000-4000-8000-000000000101")
ROLE_DOCTOR_ID = uuid.UUID("00000000-0000-4000-8000-000000000102")
ROLE_SUPER_ADMIN_ID = uuid.UUID("00000000-0000-4000-8000-000000000103")


def upgrade() -> None:
    # --- 1. Clinics & Settings ---
    op.create_table(
        "clinics",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("slug", sa.String(100), nullable=False, unique=True),
        sa.Column("registration_number", sa.String(100), nullable=True),
        sa.Column("address", sa.Text(), nullable=True),
        sa.Column("phone_e164", sa.String(20), nullable=True),
        sa.Column("timezone", sa.String(64), nullable=False, server_default="Asia/Kathmandu"),
        sa.Column("currency", sa.String(8), nullable=False, server_default="NPR"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("TIMEZONE('utc', NOW())"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("TIMEZONE('utc', NOW())"),
        ),
    )

    op.create_table(
        "clinic_settings",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "clinic_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("clinics.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column("default_language", sa.String(8), nullable=False, server_default="en"),
        sa.Column(
            "supported_languages",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text('\'["en", "ne"]\'::jsonb'),
        ),
        sa.Column("emergency_notice_en", sa.Text(), nullable=False),
        sa.Column("emergency_notice_ne", sa.Text(), nullable=False),
        sa.Column(
            "operating_hours_summary",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("TIMEZONE('utc', NOW())"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("TIMEZONE('utc', NOW())"),
        ),
    )

    op.create_table(
        "feature_flags",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "clinic_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("clinics.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("flag_key", sa.String(80), nullable=False),
        sa.Column("is_enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("description", sa.String(255), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("TIMEZONE('utc', NOW())"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("TIMEZONE('utc', NOW())"),
        ),
        sa.UniqueConstraint("clinic_id", "flag_key", name="uq_feature_flags_clinic_key"),
    )

    # --- 2. Roles, Users, UserRoles, DoctorProfiles ---
    op.create_table(
        "roles",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("name", sa.String(32), nullable=False, unique=True),
        sa.Column("description", sa.String(255), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("TIMEZONE('utc', NOW())"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("TIMEZONE('utc', NOW())"),
        ),
        sa.CheckConstraint(
            "name IN ('PATIENT', 'DOCTOR', 'SUPER_ADMIN')",
            name="ck_roles_allowed_names",
        ),
    )

    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("clerk_user_id", sa.String(128), nullable=False, unique=True),
        sa.Column(
            "clinic_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("clinics.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("email", sa.String(255), nullable=True),
        sa.Column("phone_e164", sa.String(20), nullable=True),
        sa.Column("full_name", sa.String(200), nullable=False),
        sa.Column("preferred_language", sa.String(8), nullable=False, server_default="en"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("mfa_required", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("last_verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("TIMEZONE('utc', NOW())"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("TIMEZONE('utc', NOW())"),
        ),
        sa.CheckConstraint("preferred_language IN ('en', 'ne')", name="ck_users_language"),
    )
    op.create_index("ix_users_clerk_user_id", "users", ["clerk_user_id"])
    op.create_index("ix_users_clinic_id", "users", ["clinic_id"])
    op.create_index("ix_users_phone_e164", "users", ["phone_e164"])

    op.create_table(
        "user_roles",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "role_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("roles.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "clinic_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("clinics.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "granted_by_user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("TIMEZONE('utc', NOW())"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("TIMEZONE('utc', NOW())"),
        ),
        sa.UniqueConstraint("user_id", "role_id", "clinic_id", name="uq_user_roles_scope"),
    )
    op.create_index("ix_user_roles_user_id", "user_roles", ["user_id"])
    op.create_index("ix_user_roles_clinic_id", "user_roles", ["clinic_id"])

    op.create_table(
        "doctor_profiles",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column(
            "clinic_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("clinics.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("display_name", sa.String(200), nullable=False),
        sa.Column("qualifications", sa.String(255), nullable=True),
        sa.Column("council_registration_no", sa.String(100), nullable=True),
        sa.Column("specialization", sa.String(200), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("TIMEZONE('utc', NOW())"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("TIMEZONE('utc', NOW())"),
        ),
    )
    op.create_index("ix_doctor_profiles_clinic_id", "doctor_profiles", ["clinic_id"])

    # --- 3. Patients, Consents, Family Links ---
    op.create_table(
        "patients",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "clinic_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("clinics.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("patient_code", sa.String(32), nullable=False, unique=True),
        sa.Column("full_name", sa.String(200), nullable=False),
        sa.Column("date_of_birth", sa.Date(), nullable=True),
        sa.Column("age_years", sa.Integer(), nullable=True),
        sa.Column("gender", sa.String(32), nullable=True),
        sa.Column("phone_e164", sa.String(20), nullable=True),
        sa.Column("address", sa.Text(), nullable=True),
        sa.Column("preferred_language", sa.String(8), nullable=False, server_default="en"),
        sa.Column("emergency_contact_name", sa.String(200), nullable=True),
        sa.Column("emergency_contact_phone", sa.String(20), nullable=True),
        sa.Column("is_walkin_unlinked", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("TIMEZONE('utc', NOW())"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("TIMEZONE('utc', NOW())"),
        ),
        sa.CheckConstraint("preferred_language IN ('en', 'ne')", name="ck_patients_language"),
        sa.CheckConstraint(
            "age_years IS NULL OR (age_years >= 0 AND age_years <= 130)",
            name="ck_patients_age_range",
        ),
    )
    op.create_index("ix_patients_clinic_id", "patients", ["clinic_id"])
    op.create_index("ix_patients_clinic_phone", "patients", ["clinic_id", "phone_e164"])

    op.create_table(
        "consent_records",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "clinic_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("clinics.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "patient_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("patients.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "granted_to_user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("consent_type", sa.String(32), nullable=False),
        sa.Column("status", sa.String(16), nullable=False, server_default="GRANTED"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column(
            "granted_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("TIMEZONE('utc', NOW())"),
        ),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("TIMEZONE('utc', NOW())"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("TIMEZONE('utc', NOW())"),
        ),
        sa.CheckConstraint(
            "consent_type IN ('SELF_CARE', 'FAMILY_ACCESS', 'GUARDIAN_ACCESS', 'NOTIFICATIONS')",
            name="ck_consent_type",
        ),
        sa.CheckConstraint("status IN ('GRANTED', 'REVOKED')", name="ck_consent_status"),
    )
    op.create_index("ix_consent_records_clinic_id", "consent_records", ["clinic_id"])
    op.create_index("ix_consent_records_patient_id", "consent_records", ["patient_id"])

    op.create_table(
        "user_patient_links",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "clinic_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("clinics.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "patient_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("patients.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("relationship_type", sa.String(24), nullable=False),
        sa.Column("access_level", sa.String(24), nullable=False, server_default="FULL"),
        sa.Column(
            "consent_record_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("consent_records.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("TIMEZONE('utc', NOW())"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("TIMEZONE('utc', NOW())"),
        ),
        sa.CheckConstraint(
            "relationship_type IN ('SELF', 'CHILD', 'PARENT', 'DEPENDENT', 'OTHER')",
            name="ck_upl_relationship",
        ),
        sa.CheckConstraint(
            "access_level IN ('FULL', 'BOOKING_ONLY')",
            name="ck_upl_access_level",
        ),
    )
    op.create_index("ix_user_patient_links_clinic_id", "user_patient_links", ["clinic_id"])
    op.create_index("ix_user_patient_links_user_id", "user_patient_links", ["user_id"])
    op.create_index("ix_user_patient_links_patient_id", "user_patient_links", ["patient_id"])
    op.create_index(
        "uq_active_user_patient_link",
        "user_patient_links",
        ["user_id", "patient_id"],
        unique=True,
        postgresql_where=sa.text("is_active = true"),
    )

    # --- 4. Audit Logs, Security Events, Webhooks, Rate Limit Buckets ---
    op.create_table(
        "audit_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "clinic_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("clinics.id", ondelete="RESTRICT"),
            nullable=True,
        ),
        sa.Column(
            "actor_user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("action", sa.String(100), nullable=False),
        sa.Column("resource_type", sa.String(64), nullable=False),
        sa.Column("resource_id", sa.String(64), nullable=True),
        sa.Column("outcome", sa.String(16), nullable=False),
        sa.Column("correlation_id", sa.String(64), nullable=True),
        sa.Column(
            "metadata_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("TIMEZONE('utc', NOW())"),
        ),
        sa.CheckConstraint("outcome IN ('SUCCESS', 'DENIED', 'ERROR')", name="ck_audit_outcome"),
    )
    op.create_index("ix_audit_logs_clinic_id", "audit_logs", ["clinic_id"])
    op.create_index("ix_audit_logs_actor_user_id", "audit_logs", ["actor_user_id"])
    op.create_index("ix_audit_logs_action", "audit_logs", ["action"])
    op.create_index("ix_audit_logs_created_at", "audit_logs", ["created_at"])

    op.create_table(
        "security_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column(
            "clinic_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("clinics.id", ondelete="RESTRICT"),
            nullable=True,
        ),
        sa.Column(
            "actor_user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("event_type", sa.String(80), nullable=False),
        sa.Column("severity", sa.String(16), nullable=False, server_default="MEDIUM"),
        sa.Column("ip_hash", sa.String(64), nullable=True),
        sa.Column("correlation_id", sa.String(64), nullable=True),
        sa.Column(
            "details_json",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("TIMEZONE('utc', NOW())"),
        ),
        sa.CheckConstraint(
            "severity IN ('INFO', 'LOW', 'MEDIUM', 'HIGH', 'CRITICAL')",
            name="ck_security_severity",
        ),
    )
    op.create_index("ix_security_events_clinic_id", "security_events", ["clinic_id"])
    op.create_index("ix_security_events_event_type", "security_events", ["event_type"])
    op.create_index("ix_security_events_created_at", "security_events", ["created_at"])

    op.create_table(
        "webhook_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("provider", sa.String(32), nullable=False),
        sa.Column("svix_id", sa.String(128), nullable=False, unique=True),
        sa.Column("event_type", sa.String(80), nullable=False),
        sa.Column("status", sa.String(24), nullable=False, server_default="PROCESSED"),
        sa.Column(
            "received_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("TIMEZONE('utc', NOW())"),
        ),
    )
    op.create_index("ix_webhook_events_svix_id", "webhook_events", ["svix_id"])

    op.create_table(
        "rate_limit_buckets",
        sa.Column("bucket_key", sa.String(64), primary_key=True, nullable=False),
        sa.Column("window_start_epoch", sa.BigInteger(), primary_key=True, nullable=False),
        sa.Column("request_count", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("expires_at_epoch", sa.BigInteger(), nullable=False),
    )
    op.create_index(
        "ix_rate_limit_buckets_expires_at_epoch",
        "rate_limit_buckets",
        ["expires_at_epoch"],
    )

    # --- 5. Seed Exact Three Roles & Default Clinic Configuration (Zero Admin Passwords) ---
    op.execute(
        f"""
        INSERT INTO roles (id, name, description) VALUES
            ('{ROLE_PATIENT_ID}', 'PATIENT', 'Authorized patient or family caregiver'),
            ('{ROLE_DOCTOR_ID}', 'DOCTOR', 'Ayurvedic physician with clinical workspace access'),
            ('{ROLE_SUPER_ADMIN_ID}', 'SUPER_ADMIN', 'Clinic operations and security administrator');
        """
    )
    op.execute(
        f"""
        INSERT INTO clinics (id, name, slug, timezone, currency, is_active) VALUES
            ('{DEFAULT_CLINIC_ID}', 'Vinay Ayurvedic Clinic', 'vinay-main', 'Asia/Kathmandu', 'NPR', true);

        INSERT INTO clinic_settings (
            id, clinic_id, default_language, supported_languages,
            emergency_notice_en, emergency_notice_ne, operating_hours_summary
        ) VALUES (
            '00000000-0000-4000-8000-000000000201',
            '{DEFAULT_CLINIC_ID}',
            'en',
            '["en", "ne"]'::jsonb,
            'Vinay is an outpatient clinic portal and is NOT an emergency medical service. For life-threatening symptoms, seek immediate emergency hospital care.',
            'विनय एक बाह्य रोगी क्लिनिक पोर्टल हो र यो आकस्मिक चिकित्सा सेवा होइन। प्राणघातक लक्षण देखिएमा तुरुन्त नजिकको आकस्मिक अस्पतालमा जानुहोस्।',
            '{{"timezone": "Asia/Kathmandu", "status": "configure_in_phase_2"}}'::jsonb
        );

        INSERT INTO feature_flags (id, clinic_id, flag_key, is_enabled, description) VALUES
            ('00000000-0000-4000-8000-000000000301', '{DEFAULT_CLINIC_ID}', 'panchakarma', false, 'Optional Panchakarma therapy scheduling module'),
            ('00000000-0000-4000-8000-000000000302', '{DEFAULT_CLINIC_ID}', 'pharmacy_inventory', false, 'Optional in-house pharmacy inventory module'),
            ('00000000-0000-4000-8000-000000000303', '{DEFAULT_CLINIC_ID}', 'livekit_calls', false, 'Optional WebRTC audio/video consultation calls'),
            ('00000000-0000-4000-8000-000000000304', '{DEFAULT_CLINIC_ID}', 'online_payments', false, 'Optional eSewa/Khalti payment gateway adapters');
        """
    )

    # --- 6. RLS Helper Functions & Narrow Auth Lookup/Onboarding Functions ---
    op.execute(
        """
        CREATE OR REPLACE FUNCTION public.app_current_user_id()
        RETURNS uuid
        LANGUAGE sql
        STABLE
        AS $$
            SELECT NULLIF(current_setting('app.current_user_id', true), '')::uuid;
        $$;

        CREATE OR REPLACE FUNCTION public.app_current_clinic_id()
        RETURNS uuid
        LANGUAGE sql
        STABLE
        AS $$
            SELECT NULLIF(current_setting('app.current_clinic_id', true), '')::uuid;
        $$;

        CREATE OR REPLACE FUNCTION public.app_has_role(role_name text)
        RETURNS boolean
        LANGUAGE sql
        STABLE
        AS $$
            SELECT role_name = ANY(
                string_to_array(COALESCE(current_setting('app.current_user_roles', true), ''), ',')
            );
        $$;

        CREATE OR REPLACE FUNCTION public.resolve_actor_by_clerk_id(p_clerk_user_id text)
        RETURNS TABLE (
            user_id uuid,
            clinic_id uuid,
            is_active boolean,
            mfa_required boolean,
            preferred_language varchar,
            full_name varchar,
            email varchar,
            phone_e164 varchar,
            role_names text[]
        )
        LANGUAGE sql
        STABLE
        SECURITY DEFINER
        SET search_path = public, pg_temp
        AS $$
            SELECT
                u.id AS user_id,
                u.clinic_id,
                u.is_active,
                u.mfa_required,
                u.preferred_language,
                u.full_name,
                u.email,
                u.phone_e164,
                COALESCE(
                    ARRAY_AGG(r.name ORDER BY r.name) FILTER (WHERE r.name IS NOT NULL),
                    ARRAY[]::text[]
                ) AS role_names
            FROM users u
            LEFT JOIN user_roles ur ON ur.user_id = u.id AND ur.clinic_id = u.clinic_id
            LEFT JOIN roles r ON r.id = ur.role_id
            WHERE u.clerk_user_id = p_clerk_user_id
            GROUP BY u.id;
        $$;

        CREATE OR REPLACE FUNCTION public.register_patient_from_clerk(
            p_clerk_user_id text,
            p_clinic_id uuid,
            p_phone_e164 text,
            p_email text,
            p_full_name text,
            p_preferred_language text
        )
        RETURNS uuid
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = public, pg_temp
        AS $$
        DECLARE
            v_user_id uuid;
            v_patient_role_id uuid;
            v_lang text;
        BEGIN
            SELECT id INTO v_user_id FROM users WHERE clerk_user_id = p_clerk_user_id;
            IF v_user_id IS NOT NULL THEN
                RETURN v_user_id;
            END IF;

            SELECT id INTO v_patient_role_id FROM roles WHERE name = 'PATIENT';
            IF v_patient_role_id IS NULL THEN
                RAISE EXCEPTION 'PATIENT role definition missing';
            END IF;

            v_lang := CASE WHEN p_preferred_language IN ('en', 'ne') THEN p_preferred_language ELSE 'en' END;
            v_user_id := gen_random_uuid();

            INSERT INTO users (
                id, clerk_user_id, clinic_id, email, phone_e164,
                full_name, preferred_language, is_active, mfa_required
            ) VALUES (
                v_user_id, p_clerk_user_id, p_clinic_id, p_email, p_phone_e164,
                p_full_name, v_lang, true, false
            );

            -- Strictly assign PATIENT only; privileged roles can NEVER be self-registered.
            INSERT INTO user_roles (id, user_id, role_id, clinic_id, granted_by_user_id)
            VALUES (gen_random_uuid(), v_user_id, v_patient_role_id, p_clinic_id, NULL);

            RETURN v_user_id;
        END;
        $$;
        """
    )

    # --- 7. Enable & Force Row-Level Security ---
    rls_tables = [
        "users",
        "user_roles",
        "doctor_profiles",
        "patients",
        "consent_records",
        "user_patient_links",
        "clinic_settings",
        "audit_logs",
        "security_events",
    ]
    for tbl in rls_tables:
        op.execute(f"ALTER TABLE {tbl} ENABLE ROW LEVEL SECURITY;")
        op.execute(f"ALTER TABLE {tbl} FORCE ROW LEVEL SECURITY;")

    # RLS Policies: users
    op.execute(
        """
        CREATE POLICY users_select_policy ON users FOR SELECT USING (
            id = public.app_current_user_id()
            OR (
                clinic_id = public.app_current_clinic_id()
                AND (public.app_has_role('DOCTOR') OR public.app_has_role('SUPER_ADMIN'))
            )
        );
        CREATE POLICY users_update_self_policy ON users FOR UPDATE
            USING (id = public.app_current_user_id())
            WITH CHECK (id = public.app_current_user_id());
        """
    )

    # RLS Policies: user_roles (no self-escalation!)
    op.execute(
        """
        CREATE POLICY user_roles_select_policy ON user_roles FOR SELECT USING (
            user_id = public.app_current_user_id()
            OR (clinic_id = public.app_current_clinic_id() AND public.app_has_role('SUPER_ADMIN'))
        );
        CREATE POLICY user_roles_admin_write_policy ON user_roles FOR ALL
            USING (clinic_id = public.app_current_clinic_id() AND public.app_has_role('SUPER_ADMIN'))
            WITH CHECK (clinic_id = public.app_current_clinic_id() AND public.app_has_role('SUPER_ADMIN'));
        """
    )

    # RLS Policies: doctor_profiles
    op.execute(
        """
        CREATE POLICY doctor_profiles_select_policy ON doctor_profiles FOR SELECT USING (
            is_active = true OR clinic_id = public.app_current_clinic_id()
        );
        CREATE POLICY doctor_profiles_admin_write_policy ON doctor_profiles FOR ALL
            USING (clinic_id = public.app_current_clinic_id() AND public.app_has_role('SUPER_ADMIN'))
            WITH CHECK (clinic_id = public.app_current_clinic_id() AND public.app_has_role('SUPER_ADMIN'));
        """
    )

    # RLS Policies: patients (strict patient ownership / authorized link / clinic doctor)
    op.execute(
        """
        CREATE POLICY patients_select_policy ON patients FOR SELECT USING (
            (clinic_id = public.app_current_clinic_id() AND public.app_has_role('DOCTOR'))
            OR (
                clinic_id = public.app_current_clinic_id()
                AND EXISTS (
                    SELECT 1 FROM user_patient_links upl
                    WHERE upl.patient_id = patients.id
                      AND upl.user_id = public.app_current_user_id()
                      AND upl.is_active = true
                )
            )
        );
        CREATE POLICY patients_insert_policy ON patients FOR INSERT WITH CHECK (
            clinic_id = public.app_current_clinic_id()
            AND (public.app_has_role('DOCTOR') OR public.app_has_role('PATIENT'))
        );
        CREATE POLICY patients_update_policy ON patients FOR UPDATE USING (
            (clinic_id = public.app_current_clinic_id() AND public.app_has_role('DOCTOR'))
            OR (
                clinic_id = public.app_current_clinic_id()
                AND EXISTS (
                    SELECT 1 FROM user_patient_links upl
                    WHERE upl.patient_id = patients.id
                      AND upl.user_id = public.app_current_user_id()
                      AND upl.is_active = true
                      AND upl.access_level = 'FULL'
                )
            )
        )
        WITH CHECK (clinic_id = public.app_current_clinic_id());
        """
    )

    # RLS Policies: user_patient_links (prevent arbitrary self-linking to existing patients)
    op.execute(
        """
        CREATE POLICY upl_select_policy ON user_patient_links FOR SELECT USING (
            user_id = public.app_current_user_id()
            OR (clinic_id = public.app_current_clinic_id() AND public.app_has_role('DOCTOR'))
        );
        CREATE POLICY upl_doctor_insert_policy ON user_patient_links FOR INSERT WITH CHECK (
            clinic_id = public.app_current_clinic_id()
            AND (public.app_has_role('DOCTOR') OR public.app_has_role('SUPER_ADMIN'))
        );
        CREATE POLICY upl_update_policy ON user_patient_links FOR UPDATE USING (
            (clinic_id = public.app_current_clinic_id() AND (public.app_has_role('DOCTOR') OR public.app_has_role('SUPER_ADMIN')))
            OR (user_id = public.app_current_user_id() AND clinic_id = public.app_current_clinic_id())
        )
        WITH CHECK (
            clinic_id = public.app_current_clinic_id()
            AND (
                public.app_has_role('DOCTOR')
                OR public.app_has_role('SUPER_ADMIN')
                OR (user_id = public.app_current_user_id() AND is_active = false)
            )
        );
        """
    )

    # RLS Policies: consent_records
    op.execute(
        """
        CREATE POLICY consent_select_policy ON consent_records FOR SELECT USING (
            granted_to_user_id = public.app_current_user_id()
            OR (clinic_id = public.app_current_clinic_id() AND public.app_has_role('DOCTOR'))
        );
        CREATE POLICY consent_insert_policy ON consent_records FOR INSERT WITH CHECK (
            clinic_id = public.app_current_clinic_id()
            AND (public.app_has_role('DOCTOR') OR granted_to_user_id = public.app_current_user_id())
        );
        CREATE POLICY consent_update_policy ON consent_records FOR UPDATE USING (
            clinic_id = public.app_current_clinic_id()
            AND (public.app_has_role('DOCTOR') OR granted_to_user_id = public.app_current_user_id())
        )
        WITH CHECK (clinic_id = public.app_current_clinic_id());
        """
    )

    # RLS Policies: clinic_settings
    op.execute(
        """
        CREATE POLICY clinic_settings_select_policy ON clinic_settings FOR SELECT USING (true);
        CREATE POLICY clinic_settings_admin_write_policy ON clinic_settings FOR ALL
            USING (clinic_id = public.app_current_clinic_id() AND public.app_has_role('SUPER_ADMIN'))
            WITH CHECK (clinic_id = public.app_current_clinic_id() AND public.app_has_role('SUPER_ADMIN'));
        """
    )

    # RLS Policies: audit_logs & security_events (append-only for runtime role; readable by SUPER_ADMIN)
    op.execute(
        """
        CREATE POLICY audit_logs_insert_policy ON audit_logs FOR INSERT WITH CHECK (true);
        CREATE POLICY audit_logs_select_policy ON audit_logs FOR SELECT USING (
            public.app_has_role('SUPER_ADMIN')
            AND (clinic_id IS NULL OR clinic_id = public.app_current_clinic_id())
        );

        CREATE POLICY security_events_insert_policy ON security_events FOR INSERT WITH CHECK (true);
        CREATE POLICY security_events_select_policy ON security_events FOR SELECT USING (
            public.app_has_role('SUPER_ADMIN')
            AND (clinic_id IS NULL OR clinic_id = public.app_current_clinic_id())
        );
        """
    )

    # --- 8. Least-Privilege Runtime Role Grants (vinay_app) ---
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'vinay_app') THEN
                GRANT USAGE ON SCHEMA public TO vinay_app;
                GRANT SELECT ON clinics, roles, feature_flags, clinic_settings, doctor_profiles TO vinay_app;
                GRANT SELECT, INSERT, UPDATE ON users, user_roles, patients, consent_records, user_patient_links TO vinay_app;
                GRANT DELETE ON user_roles TO vinay_app;
                GRANT SELECT, INSERT ON audit_logs, security_events TO vinay_app;
                REVOKE UPDATE, DELETE ON audit_logs, security_events FROM vinay_app;
                GRANT SELECT, INSERT, UPDATE ON webhook_events, rate_limit_buckets TO vinay_app;
                GRANT EXECUTE ON FUNCTION public.app_current_user_id() TO vinay_app;
                GRANT EXECUTE ON FUNCTION public.app_current_clinic_id() TO vinay_app;
                GRANT EXECUTE ON FUNCTION public.app_has_role(text) TO vinay_app;
                GRANT EXECUTE ON FUNCTION public.resolve_actor_by_clerk_id(text) TO vinay_app;
                GRANT EXECUTE ON FUNCTION public.register_patient_from_clerk(text, uuid, text, text, text, text) TO vinay_app;
            END IF;
        END
        $$;
        """
    )


def downgrade() -> None:
    op.execute(
        "DROP FUNCTION IF EXISTS public.register_patient_from_clerk(text, uuid, text, text, text, text);"
    )
    op.execute("DROP FUNCTION IF EXISTS public.resolve_actor_by_clerk_id(text);")
    op.execute("DROP FUNCTION IF EXISTS public.app_has_role(text);")
    op.execute("DROP FUNCTION IF EXISTS public.app_current_clinic_id();")
    op.execute("DROP FUNCTION IF EXISTS public.app_current_user_id();")

    op.drop_table("rate_limit_buckets")
    op.drop_table("webhook_events")
    op.drop_table("security_events")
    op.drop_table("audit_logs")
    op.drop_table("user_patient_links")
    op.drop_table("consent_records")
    op.drop_table("patients")
    op.drop_table("doctor_profiles")
    op.drop_table("user_roles")
    op.drop_table("users")
    op.drop_table("roles")
    op.drop_table("feature_flags")
    op.drop_table("clinic_settings")
    op.drop_table("clinics")
