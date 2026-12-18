"""Replace the broad queue read with a token-only public projection."""

from collections.abc import Sequence

from alembic import op

revision: str = "0011_public_queue_projection"
down_revision: str | Sequence[str] | None = "0010_waiting_room_public_read"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("DROP POLICY IF EXISTS phase2_waiting_room_runtime_read ON queue_entries")
    op.execute("""
        CREATE TABLE public_waiting_room_tokens (
            clinic_id uuid NOT NULL REFERENCES clinics(id) ON DELETE CASCADE,
            local_date date NOT NULL,
            token_label varchar(16) NOT NULL,
            state varchar(24) NOT NULL CHECK (state IN ('WAITING','CALLED','IN_CONSULTATION')),
            checked_in_at timestamptz NOT NULL,
            updated_at timestamptz NOT NULL DEFAULT TIMEZONE('utc', NOW()),
            PRIMARY KEY (clinic_id, local_date, token_label)
        );
        CREATE INDEX ix_public_waiting_room_order
            ON public_waiting_room_tokens (clinic_id, local_date, checked_in_at, token_label);
        GRANT SELECT, INSERT, UPDATE, DELETE ON public_waiting_room_tokens TO vinay_app;
        ALTER TABLE public_waiting_room_tokens ENABLE ROW LEVEL SECURITY;
        ALTER TABLE public_waiting_room_tokens FORCE ROW LEVEL SECURITY;
        CREATE POLICY public_waiting_room_runtime_write ON public_waiting_room_tokens FOR ALL
            USING (current_user = 'vinay_app')
            WITH CHECK (current_user = 'vinay_app');
        CREATE POLICY public_waiting_room_migrator_access ON public_waiting_room_tokens FOR ALL
            USING (current_user = 'vinay_migrator')
            WITH CHECK (current_user = 'vinay_migrator');
        INSERT INTO public_waiting_room_tokens (clinic_id, local_date, token_label, state, checked_in_at)
        SELECT clinic_id, local_date, token_label, state, checked_in_at
        FROM queue_entries
        WHERE state IN ('WAITING','CALLED','IN_CONSULTATION');
    """)


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS public_waiting_room_tokens CASCADE")
    op.execute("""
        CREATE POLICY phase2_waiting_room_runtime_read ON queue_entries FOR SELECT
        USING (current_user = 'vinay_app')
    """)
