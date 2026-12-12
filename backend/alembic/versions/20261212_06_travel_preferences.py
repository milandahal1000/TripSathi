"""Store optional recommendation defaults on the owning account."""

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

from alembic import op

revision = "20261212_06"
down_revision = "20261211_05"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("users", sa.Column("travel_preferences", JSONB(), nullable=True))


def downgrade():
    op.drop_column("users", "travel_preferences")
