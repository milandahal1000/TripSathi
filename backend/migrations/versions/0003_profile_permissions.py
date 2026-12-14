"""Allow the application to manage traveler profiles."""

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("GRANT UPDATE (name, email), DELETE ON accounts TO tripsathi")


def downgrade():
    op.execute("REVOKE UPDATE (name, email), DELETE ON accounts FROM tripsathi")
