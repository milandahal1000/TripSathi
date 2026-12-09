"""Add a token version for immediate user-session revocation."""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20261209_02"
down_revision: str | None = "20261209_01"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("token_version", sa.Integer(), server_default="0", nullable=False),
    )


def downgrade() -> None:
    op.drop_column("users", "token_version")
