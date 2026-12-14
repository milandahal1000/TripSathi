"""Keep admin membership read-only for FastAPI and limit catalog edits by column."""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

editable = {
    "destinations": "description, access, tags, source_url, checked_on",
    "prices": "low, high, evidence, notes, source_url, checked_on",
}


def upgrade():
    op.create_table(
        "administrators",
        sa.Column(
            "account_id",
            sa.Uuid(),
            sa.ForeignKey("accounts.id", ondelete="CASCADE"),
            primary_key=True,
        ),
    )
    op.execute("GRANT SELECT ON administrators TO tripsathi")
    for table, columns in editable.items():
        op.execute(f"GRANT UPDATE ({columns}) ON {table} TO tripsathi")


def downgrade():
    for table, columns in editable.items():
        op.execute(f"REVOKE UPDATE ({columns}) ON {table} FROM tripsathi")
    op.drop_table("administrators")
