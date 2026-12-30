"""Keep optional planning assumptions separate from catalog quotes."""

import sqlalchemy as sa
from alembic import op

revision = "0007"
down_revision = "0006"


def upgrade():
    op.create_table(
        "simulated_rates",
        sa.Column("id", sa.Text, sa.ForeignKey("prices.id"), primary_key=True),
        sa.Column("low", sa.Integer, nullable=False),
        sa.Column("high", sa.Integer, nullable=False),
        sa.Column("capacity", sa.Integer),
        sa.Column("confirmed_capacity", sa.Integer),
        sa.CheckConstraint("low >= 0 AND high >= low AND high <= 10000000"),
        sa.CheckConstraint("capacity BETWEEN 1 AND 20"),
        sa.CheckConstraint(
            "confirmed_capacity BETWEEN 1 AND 20 AND capacity IS NOT NULL OR confirmed_capacity IS NULL"
        ),
    )
    op.execute(
        "GRANT SELECT, UPDATE (low, high, capacity, confirmed_capacity) ON simulated_rates TO tripsathi"
    )
    op.execute("GRANT UPDATE (charge_unit) ON prices TO tripsathi")


def downgrade():
    op.execute("REVOKE UPDATE (charge_unit) ON prices FROM tripsathi")
    op.drop_table("simulated_rates")
