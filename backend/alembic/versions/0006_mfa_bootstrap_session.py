"""Allow a newly provisioned privileged user to complete first-time MFA setup."""

from collections.abc import Sequence

from alembic import op

revision: str = "0006_mfa_bootstrap_session"
down_revision: str | Sequence[str] | None = "0005_phase2_scheduling_queue"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("""
        CREATE OR REPLACE FUNCTION public.native_mark_session_mfa(p_token_hash text)
        RETURNS void LANGUAGE sql SECURITY DEFINER SET search_path = public, pg_temp AS $$
            UPDATE auth_sessions SET mfa_verified = true
            WHERE token_hash = p_token_hash AND revoked_at IS NULL;
        $$;
        REVOKE ALL ON FUNCTION public.native_mark_session_mfa(text) FROM PUBLIC;
        GRANT EXECUTE ON FUNCTION public.native_mark_session_mfa(text) TO vinay_app;
    """)


def downgrade() -> None:
    op.execute("DROP FUNCTION IF EXISTS public.native_mark_session_mfa(text)")
