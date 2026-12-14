"""Preserve the imported catalog and allow admins to manage listings."""

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None

new_fields = "name, district, hub, status, cover"
create_fields = new_fields + ", description, access, tags, source_url, checked_on"


def upgrade():
    op.add_column("destinations", sa.Column("cover", sa.LargeBinary()))
    op.add_column(
        "destinations",
        sa.Column("status", sa.Text(), nullable=False, server_default="published"),
    )
    op.alter_column("destinations", "status", server_default="draft")
    op.create_check_constraint(
        "destination_status",
        "destinations",
        "status IN ('draft', 'published', 'archived')",
    )
    op.create_index(
        "destination_name_ci",
        "destinations",
        [sa.text("lower(btrim(name))")],
        unique=True,
    )
    # Reserve the ten workbook IDs even when migrations run before the first seed.
    op.execute("CREATE SEQUENCE destination_number MINVALUE 11 MAXVALUE 999999999")
    op.execute(
        "SELECT setval('destination_number', "
        "greatest(10, max(substr(id, 2)::bigint)) + 1, false) "
        "FROM destinations WHERE id ~ '^D[0-9]+$'"
    )
    op.alter_column(
        "destinations",
        "id",
        server_default=sa.text("'D' || nextval('destination_number')::text"),
    )
    op.execute("GRANT USAGE ON SEQUENCE destination_number TO tripsathi")
    op.execute(f"GRANT INSERT ({create_fields}) ON destinations TO tripsathi")
    op.execute(f"GRANT UPDATE ({new_fields}) ON destinations TO tripsathi")


def downgrade():
    # Old releases expose every row and cannot represent uploaded covers.
    if op.get_bind().scalar(
        sa.text(
            "SELECT EXISTS (SELECT 1 FROM destinations "
            "WHERE status <> 'published' OR cover IS NOT NULL)"
        )
    ):
        raise RuntimeError(
            "Resolve hidden destinations and uploaded covers before downgrading."
        )
    op.execute(f"REVOKE UPDATE ({new_fields}) ON destinations FROM tripsathi")
    op.execute(f"REVOKE INSERT ({create_fields}) ON destinations FROM tripsathi")
    op.alter_column("destinations", "id", server_default=None)
    op.execute("DROP SEQUENCE destination_number")
    op.drop_index("destination_name_ci", table_name="destinations")
    op.drop_constraint("destination_status", "destinations")
    op.drop_column("destinations", "status")
    op.drop_column("destinations", "cover")
