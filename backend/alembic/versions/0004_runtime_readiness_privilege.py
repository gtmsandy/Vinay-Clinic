"""Allow the restricted runtime role to read the migration revision only."""

from collections.abc import Sequence

from alembic import op

revision: str = "0004_runtime_readiness_privilege"
down_revision: str | Sequence[str] | None = "0003_secure_native_auth_access"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("GRANT SELECT ON TABLE alembic_version TO vinay_app")


def downgrade() -> None:
    op.execute("REVOKE SELECT ON TABLE alembic_version FROM vinay_app")
