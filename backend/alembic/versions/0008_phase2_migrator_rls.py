"""Allow the dedicated migration role to maintain Phase 2 tables under forced RLS."""

from collections.abc import Sequence

from alembic import op

revision: str = "0008_phase2_migrator_rls"
down_revision: str | Sequence[str] | None = "0007_provisioning_rls_policy"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    for table in (
        "clinic_hours", "consultation_services", "doctor_availability", "schedule_exceptions",
        "appointments", "appointment_status_history", "queue_counters", "queue_entries",
        "urgent_requests", "notifications",
    ):
        op.execute(f"""
            CREATE POLICY native_migrator_access ON {table} FOR ALL
            USING (current_user = 'vinay_migrator')
            WITH CHECK (current_user = 'vinay_migrator')
        """)


def downgrade() -> None:
    for table in (
        "clinic_hours", "consultation_services", "doctor_availability", "schedule_exceptions",
        "appointments", "appointment_status_history", "queue_counters", "queue_entries",
        "urgent_requests", "notifications",
    ):
        op.execute(f"DROP POLICY IF EXISTS native_migrator_access ON {table}")
