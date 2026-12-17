"""Permit the migration role to provision doctor profiles without weakening runtime RLS."""

from collections.abc import Sequence

from alembic import op

revision: str = "0007_provisioning_rls_policy"
down_revision: str | Sequence[str] | None = "0006_mfa_bootstrap_session"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("""
        CREATE POLICY native_migrator_access ON doctor_profiles FOR ALL
        USING (current_user = 'vinay_migrator')
        WITH CHECK (current_user = 'vinay_migrator')
    """)


def downgrade() -> None:
    op.execute("DROP POLICY IF EXISTS native_migrator_access ON doctor_profiles")
