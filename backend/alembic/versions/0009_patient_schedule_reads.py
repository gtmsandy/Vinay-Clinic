"""Allow authenticated patients to read non-sensitive booking availability."""

from collections.abc import Sequence

from alembic import op

revision: str = "0009_patient_schedule_reads"
down_revision: str | Sequence[str] | None = "0008_phase2_migrator_rls"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("""
        CREATE POLICY phase2_clinic_hours_patient_read ON clinic_hours FOR SELECT
        USING (clinic_id = public.app_current_clinic_id() AND is_active = true);
        CREATE POLICY phase2_availability_patient_read ON doctor_availability FOR SELECT
        USING (clinic_id = public.app_current_clinic_id() AND is_active = true);
    """)


def downgrade() -> None:
    op.execute("DROP POLICY IF EXISTS phase2_clinic_hours_patient_read ON clinic_hours")
    op.execute("DROP POLICY IF EXISTS phase2_availability_patient_read ON doctor_availability")
