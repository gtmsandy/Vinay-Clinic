"""Expose a token-only public waiting-room read through the runtime role."""

from collections.abc import Sequence

from alembic import op

revision: str = "0010_waiting_room_public_read"
down_revision: str | Sequence[str] | None = "0009_patient_schedule_reads"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("""
        CREATE POLICY phase2_waiting_room_runtime_read ON queue_entries FOR SELECT
        USING (current_user = 'vinay_app');
    """)


def downgrade() -> None:
    op.execute("DROP POLICY IF EXISTS phase2_waiting_room_runtime_read ON queue_entries")
