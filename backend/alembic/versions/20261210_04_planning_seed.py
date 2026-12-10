"""Remember the one-time catalog enrichment on existing and fresh databases."""

import sqlalchemy as sa

from alembic import op

revision = "20261210_04"
down_revision = "20261209_03"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "destinations",
        sa.Column(
            "planning_seed_applied",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )


def downgrade() -> None:
    op.drop_column("destinations", "planning_seed_applied")
