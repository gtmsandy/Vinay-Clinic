"""Move native authentication lookups behind narrowly scoped definer functions."""

# SQL function bodies are kept readable as SQL rather than artificially wrapped Python strings.
# ruff: noqa: E501

from collections.abc import Sequence

from alembic import op

revision: str = "0003_secure_native_auth_access"
down_revision: str | Sequence[str] | None = "0002_native_auth"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # The runtime role must never be able to turn a client-controlled GUC into an RLS bypass.
    for table in (
        "users",
        "user_roles",
        "patients",
        "user_patient_links",
        "auth_sessions",
        "mfa_enrollments",
        "recovery_codes",
    ):
        if table == "auth_sessions":
            op.execute("DROP POLICY IF EXISTS auth_sessions_owner ON auth_sessions")
        if table == "mfa_enrollments":
            op.execute("DROP POLICY IF EXISTS mfa_enrollments_owner ON mfa_enrollments")
        if table == "recovery_codes":
            op.execute("DROP POLICY IF EXISTS recovery_codes_owner ON recovery_codes")
        op.execute(f"""
            CREATE POLICY native_migrator_access ON {table} FOR ALL
            USING (current_user = 'vinay_migrator')
            WITH CHECK (current_user = 'vinay_migrator')
        """)

    for table in ("mfa_enrollments", "recovery_codes"):
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")

    op.execute("""
        CREATE POLICY auth_sessions_actor ON auth_sessions FOR SELECT
        USING (user_id::text = current_setting('app.current_user_id', true))
    """)
    op.execute("""
        CREATE POLICY mfa_actor ON mfa_enrollments FOR SELECT
        USING (user_id::text = current_setting('app.current_user_id', true))
    """)
    op.execute("""
        CREATE POLICY recovery_actor ON recovery_codes FOR SELECT
        USING (user_id::text = current_setting('app.current_user_id', true))
    """)

    op.execute(
        """
        CREATE OR REPLACE FUNCTION public.native_register_patient(
            p_clinic_id uuid, p_phone_e164 text, p_full_name text,
            p_preferred_language text, p_password_hash text, p_patient_code text
        ) RETURNS TABLE(user_id uuid, patient_id uuid)
        LANGUAGE plpgsql SECURITY DEFINER SET search_path = public, pg_temp AS $$
        DECLARE v_user_id uuid := gen_random_uuid(); v_patient_id uuid := gen_random_uuid();
        v_role_id uuid;
        BEGIN
            INSERT INTO users (id, clinic_id, phone_e164, full_name, preferred_language,
                password_hash, phone_verified, is_active, mfa_required)
            VALUES (v_user_id, p_clinic_id, p_phone_e164, p_full_name,
                CASE WHEN p_preferred_language IN ('en', 'ne') THEN p_preferred_language ELSE 'en' END,
                p_password_hash, false, true, false);
            SELECT id INTO v_role_id FROM roles WHERE name = 'PATIENT';
            INSERT INTO user_roles (id, user_id, role_id, clinic_id)
                VALUES (gen_random_uuid(), v_user_id, v_role_id, p_clinic_id);
            INSERT INTO patients (id, clinic_id, patient_code, full_name, phone_e164, preferred_language)
                VALUES (v_patient_id, p_clinic_id, p_patient_code, p_full_name,
                    p_phone_e164, CASE WHEN p_preferred_language IN ('en', 'ne') THEN p_preferred_language ELSE 'en' END);
            INSERT INTO user_patient_links
                (id, clinic_id, user_id, patient_id, relationship_type, access_level, is_active)
                VALUES (gen_random_uuid(), p_clinic_id, v_user_id, v_patient_id, 'SELF', 'FULL', true);
            RETURN QUERY SELECT v_user_id, v_patient_id;
        END; $$;

        CREATE OR REPLACE FUNCTION public.native_login_lookup(p_identifier text)
        RETURNS TABLE(user_id uuid, clinic_id uuid, full_name varchar, preferred_language varchar,
            password_hash varchar, is_active boolean, mfa_required boolean, role_names text[])
        LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public, pg_temp AS $$
            SELECT u.id, u.clinic_id, u.full_name, u.preferred_language, u.password_hash,
                u.is_active, u.mfa_required,
                COALESCE(array_agg(r.name) FILTER (WHERE r.name IS NOT NULL), ARRAY[]::text[])
            FROM users u LEFT JOIN user_roles ur ON ur.user_id = u.id
                LEFT JOIN roles r ON r.id = ur.role_id
            WHERE u.phone_e164 = p_identifier OR lower(u.email) = lower(p_identifier)
                OR lower(u.username) = lower(p_identifier)
            GROUP BY u.id;
        $$;

        CREATE OR REPLACE FUNCTION public.native_session_actor(p_token_hash text)
        RETURNS TABLE(user_id uuid, mfa_verified boolean, clinic_id uuid, full_name varchar,
            preferred_language varchar, is_active boolean, mfa_required boolean,
            expires_at timestamptz, role_names text[])
        LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public, pg_temp AS $$
            SELECT s.user_id, s.mfa_verified, u.clinic_id, u.full_name, u.preferred_language,
                u.is_active, u.mfa_required, s.expires_at,
                COALESCE(array_agg(r.name) FILTER (WHERE r.name IS NOT NULL), ARRAY[]::text[])
            FROM auth_sessions s JOIN users u ON u.id = s.user_id
                LEFT JOIN user_roles ur ON ur.user_id = u.id AND ur.clinic_id = u.clinic_id
                LEFT JOIN roles r ON r.id = ur.role_id
            WHERE s.token_hash = p_token_hash AND s.revoked_at IS NULL
            GROUP BY s.user_id, s.mfa_verified, u.clinic_id, u.full_name, u.preferred_language,
                u.is_active, u.mfa_required, s.expires_at;
        $$;

        CREATE OR REPLACE FUNCTION public.native_create_session(
            p_user_id uuid, p_token_hash text, p_csrf_token text,
            p_mfa_verified boolean, p_expires_at timestamptz
        ) RETURNS void LANGUAGE sql SECURITY DEFINER SET search_path = public, pg_temp AS $$
            INSERT INTO auth_sessions (id, user_id, token_hash, csrf_token, mfa_verified, expires_at)
            VALUES (gen_random_uuid(), p_user_id, p_token_hash, p_csrf_token, p_mfa_verified, p_expires_at);
        $$;

        CREATE OR REPLACE FUNCTION public.native_revoke_session(p_token_hash text)
        RETURNS void LANGUAGE sql SECURITY DEFINER SET search_path = public, pg_temp AS $$
            UPDATE auth_sessions SET revoked_at = TIMEZONE('utc', NOW()) WHERE token_hash = p_token_hash;
        $$;

        CREATE OR REPLACE FUNCTION public.native_revoke_all_sessions(p_user_id uuid)
        RETURNS void LANGUAGE sql SECURITY DEFINER SET search_path = public, pg_temp AS $$
            UPDATE auth_sessions SET revoked_at = TIMEZONE('utc', NOW()) WHERE user_id = p_user_id;
        $$;

        CREATE OR REPLACE FUNCTION public.native_mfa_get(p_user_id uuid)
        RETURNS TABLE(encrypted_secret text, enabled boolean)
        LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public, pg_temp AS $$
            SELECT m.encrypted_secret, m.enabled FROM mfa_enrollments m WHERE m.user_id = p_user_id;
        $$;

        CREATE OR REPLACE FUNCTION public.native_mfa_upsert(p_user_id uuid, p_secret text)
        RETURNS void LANGUAGE sql SECURITY DEFINER SET search_path = public, pg_temp AS $$
            INSERT INTO mfa_enrollments (id, user_id, encrypted_secret, enabled)
            VALUES (gen_random_uuid(), p_user_id, p_secret, false)
            ON CONFLICT (user_id) DO UPDATE SET encrypted_secret = EXCLUDED.encrypted_secret,
                enabled = false, updated_at = TIMEZONE('utc', NOW());
        $$;

        CREATE OR REPLACE FUNCTION public.native_mfa_enable(p_user_id uuid)
        RETURNS void LANGUAGE sql SECURITY DEFINER SET search_path = public, pg_temp AS $$
            UPDATE mfa_enrollments SET enabled = true, updated_at = TIMEZONE('utc', NOW())
            WHERE user_id = p_user_id;
        $$;

        CREATE OR REPLACE FUNCTION public.native_update_language(p_user_id uuid, p_language text)
        RETURNS void LANGUAGE sql SECURITY DEFINER SET search_path = public, pg_temp AS $$
            UPDATE users SET preferred_language = CASE WHEN p_language IN ('en', 'ne') THEN p_language ELSE 'en' END,
                updated_at = TIMEZONE('utc', NOW()) WHERE id = p_user_id;
        $$;
        """
    )
    op.execute("DROP FUNCTION IF EXISTS public.resolve_actor_by_clerk_id(text)")
    op.execute(
        "DROP FUNCTION IF EXISTS public.register_patient_from_clerk(text, uuid, text, text, text, text)"
    )
    op.execute(
        "REVOKE ALL ON FUNCTION public.native_register_patient(uuid,text,text,text,text,text) FROM PUBLIC"
    )
    op.execute(
        "GRANT EXECUTE ON FUNCTION public.native_register_patient(uuid,text,text,text,text,text) TO vinay_app"
    )
    op.execute(
        "GRANT EXECUTE ON FUNCTION public.native_login_lookup(text), public.native_session_actor(text) TO vinay_app"
    )
    op.execute(
        "GRANT EXECUTE ON FUNCTION public.native_create_session(uuid,text,text,boolean,timestamptz) TO vinay_app"
    )
    op.execute(
        "GRANT EXECUTE ON FUNCTION public.native_revoke_session(text), public.native_revoke_all_sessions(uuid) TO vinay_app"
    )
    op.execute(
        "GRANT EXECUTE ON FUNCTION public.native_mfa_get(uuid), public.native_mfa_upsert(uuid,text), public.native_mfa_enable(uuid) TO vinay_app"
    )
    op.execute("GRANT EXECUTE ON FUNCTION public.native_update_language(uuid,text) TO vinay_app")
    op.execute("GRANT SELECT ON TABLE alembic_version TO vinay_app")


def downgrade() -> None:
    for name, signature in (
        ("native_register_patient", "uuid,text,text,text,text,text"),
        ("native_login_lookup", "text"),
        ("native_session_actor", "text"),
        ("native_create_session", "uuid,text,text,boolean,timestamptz"),
        ("native_revoke_session", "text"),
        ("native_revoke_all_sessions", "uuid"),
        ("native_mfa_get", "uuid"),
        ("native_mfa_upsert", "uuid,text"),
        ("native_mfa_enable", "uuid"),
        ("native_update_language", "uuid,text"),
    ):
        op.execute(f"DROP FUNCTION IF EXISTS public.{name}({signature})")
