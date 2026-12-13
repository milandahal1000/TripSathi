"""Create travel catalog

Revision ID: 0001
Create Date: 2026-12-14 00:14:50.183523

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0001"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "destinations",
        sa.Column("id", sa.Text(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("district", sa.Text(), nullable=False),
        sa.Column("hub", sa.Text(), nullable=False),
        sa.Column("tags", sa.ARRAY(sa.Text()), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("access", sa.Text(), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column("checked_on", sa.Date(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )
    op.create_table(
        "nearby_places",
        sa.Column("id", sa.Text(), nullable=False),
        sa.Column("destination_id", sa.Text(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("tags", sa.ARRAY(sa.Text()), nullable=False),
        sa.Column("distance", sa.Text(), nullable=True),
        sa.Column("travel_or_visit_time", sa.Text(), nullable=True),
        sa.Column("access", sa.Text(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column("checked_on", sa.Date(), nullable=False),
        sa.ForeignKeyConstraint(
            ["destination_id"],
            ["destinations.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "prices",
        sa.Column("id", sa.Text(), nullable=False),
        sa.Column("destination_id", sa.Text(), nullable=False),
        sa.Column("low", sa.Integer(), nullable=True),
        sa.Column("high", sa.Integer(), nullable=True),
        sa.Column("currency", sa.Text(), nullable=False),
        sa.Column("charge_unit", sa.Text(), nullable=False),
        sa.Column("visitor_category", sa.Text(), nullable=True),
        sa.Column("evidence", sa.Text(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column("checked_on", sa.Date(), nullable=False),
        sa.CheckConstraint("(low IS NULL) = (evidence = 'Quote needed')"),
        sa.CheckConstraint(
            "low >= 0 AND (high IS NULL OR (low IS NOT NULL AND high >= low))"
        ),
        sa.ForeignKeyConstraint(
            ["destination_id"],
            ["destinations.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "activities",
        sa.Column("id", sa.Text(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("tags", sa.ARRAY(sa.Text()), nullable=False),
        sa.Column("minutes", sa.Integer(), nullable=True),
        sa.Column("start_times", sa.ARRAY(sa.Time()), nullable=True),
        sa.Column("max_group", sa.Integer(), nullable=True),
        sa.Column("schedule_notes", sa.Text(), nullable=True),
        sa.Column("schedule_checked_on", sa.Date(), nullable=True),
        sa.CheckConstraint("max_group > 0"),
        sa.CheckConstraint("minutes > 0"),
        sa.ForeignKeyConstraint(
            ["id"],
            ["prices.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "nearby_links",
        sa.Column("nearby_id", sa.Text(), nullable=False),
        sa.Column("option_id", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(
            ["nearby_id"],
            ["nearby_places.id"],
        ),
        sa.ForeignKeyConstraint(
            ["option_id"],
            ["prices.id"],
        ),
        sa.PrimaryKeyConstraint("nearby_id", "option_id"),
    )
    op.create_table(
        "stays_and_meals",
        sa.Column("id", sa.Text(), nullable=False),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("area", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(
            ["id"],
            ["prices.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "transport",
        sa.Column("id", sa.Text(), nullable=False),
        sa.Column("route", sa.Text(), nullable=False),
        sa.Column("mode", sa.Text(), nullable=False),
        sa.Column("travel_time", sa.Text(), nullable=True),
        sa.Column("capacity", sa.Integer(), nullable=True),
        sa.CheckConstraint("capacity > 0"),
        sa.ForeignKeyConstraint(
            ["id"],
            ["prices.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "route_legs",
        sa.Column("transport_id", sa.Text(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("origin", sa.Text(), nullable=False),
        sa.Column("endpoint", sa.Text(), nullable=False),
        sa.Column("departure", sa.Time(), nullable=True),
        sa.Column("min_minutes", sa.Integer(), nullable=True),
        sa.Column("max_minutes", sa.Integer(), nullable=True),
        sa.CheckConstraint(
            "position > 0 AND min_minutes > 0 AND max_minutes >= min_minutes"
        ),
        sa.ForeignKeyConstraint(
            ["transport_id"],
            ["transport.id"],
        ),
        sa.PrimaryKeyConstraint("transport_id", "position"),
    )

    op.execute(
        "GRANT SELECT ON destinations, nearby_places, prices, activities, "
        "transport, route_legs, stays_and_meals, nearby_links TO tripsathi"
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table("route_legs")
    op.drop_table("transport")
    op.drop_table("stays_and_meals")
    op.drop_table("nearby_links")
    op.drop_table("activities")
    op.drop_table("prices")
    op.drop_table("nearby_places")
    op.drop_table("destinations")
