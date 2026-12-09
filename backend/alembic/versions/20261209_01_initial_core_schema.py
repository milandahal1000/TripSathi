"""Create the initial account, destination and itinerary schema.

Revision ID: 20261209_01
Revises:
Create Date: 2026-12-09
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "20261209_01"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create the five schema areas with currently approved field definitions."""

    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("display_name", sa.String(length=120), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=16), server_default="user", nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint("role IN ('user', 'admin')", name="ck_users_role"),
        sa.CheckConstraint(
            "email = lower(trim(email))", name="ck_users_email_normalized"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email", name="uq_users_email"),
    )

    op.create_table(
        "destinations",
        sa.Column("id", sa.String(length=20), nullable=False),
        sa.Column("name_en", sa.String(length=200), nullable=False),
        sa.Column("name_ne", sa.String(length=200), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("region", sa.String(length=120), nullable=True),
        sa.Column("district", sa.String(length=120), nullable=True),
        sa.Column("province", sa.String(length=120), nullable=True),
        sa.Column("latitude", sa.Numeric(precision=9, scale=6), nullable=True),
        sa.Column("longitude", sa.Numeric(precision=9, scale=6), nullable=True),
        sa.Column("altitude_m", sa.Integer(), nullable=True),
        sa.Column("location", sa.String(length=255), nullable=True),
        sa.Column("category", sa.String(length=100), nullable=True),
        sa.Column(
            "tags",
            postgresql.ARRAY(sa.String(length=80)),
            server_default=sa.text("'{}'::varchar[]"),
            nullable=False,
        ),
        sa.Column("difficulty", sa.String(length=40), nullable=True),
        sa.Column("estimated_daily_cost_npr", sa.Numeric(precision=12, scale=2)),
        sa.Column("visit_duration_minutes", sa.Integer(), nullable=True),
        sa.Column("typical_stay_days", sa.SmallInteger(), nullable=True),
        sa.Column("daily_budget_tier", sa.String(length=20), nullable=True),
        sa.Column("nearest_transport_hub", sa.String(length=200), nullable=True),
        sa.Column("travel_from_kathmandu", sa.Text(), nullable=True),
        sa.Column("source_reference", sa.Text(), nullable=True),
        sa.Column("source_url", sa.Text(), nullable=True),
        sa.Column("source_retrieved_at", sa.Date(), nullable=True),
        sa.Column("source_license", sa.Text(), nullable=True),
        sa.Column("cost_assumption", sa.Text(), nullable=True),
        sa.Column(
            "data_status",
            sa.String(length=24),
            server_default="unknown",
            nullable=False,
        ),
        sa.Column(
            "verified_fields",
            postgresql.ARRAY(sa.String(length=80)),
            server_default=sa.text("'{}'::varchar[]"),
            nullable=False,
        ),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "latitude IS NULL OR latitude BETWEEN -90 AND 90",
            name="ck_destinations_latitude_range",
        ),
        sa.CheckConstraint(
            "longitude IS NULL OR longitude BETWEEN -180 AND 180",
            name="ck_destinations_longitude_range",
        ),
        sa.CheckConstraint(
            "estimated_daily_cost_npr IS NULL OR estimated_daily_cost_npr >= 0",
            name="ck_destinations_daily_cost_nonnegative",
        ),
        sa.CheckConstraint(
            "visit_duration_minutes IS NULL OR visit_duration_minutes > 0",
            name="ck_destinations_visit_duration_positive",
        ),
        sa.CheckConstraint(
            "typical_stay_days IS NULL OR typical_stay_days > 0",
            name="ck_destinations_stay_days_positive",
        ),
        sa.CheckConstraint(
            "data_status IN ('verified', 'partly_verified', 'approximate', 'unknown')",
            name="ck_destinations_data_status",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_destinations_active_province", "destinations", ["is_active", "province"]
    )
    op.create_index("ix_destinations_category", "destinations", ["category"])

    op.create_table(
        "destination_months",
        sa.Column("destination_id", sa.String(length=20), nullable=False),
        sa.Column("month", sa.SmallInteger(), nullable=False),
        sa.Column(
            "suitability",
            sa.String(length=16),
            server_default="unknown",
            nullable=False,
        ),
        sa.Column("source_reference", sa.Text(), nullable=True),
        sa.Column("source_url", sa.Text(), nullable=True),
        sa.Column("source_retrieved_at", sa.Date(), nullable=True),
        sa.Column("evidence_notes", sa.Text(), nullable=True),
        sa.CheckConstraint(
            "month BETWEEN 1 AND 12", name="ck_destination_months_month"
        ),
        sa.CheckConstraint(
            "suitability IN ('suitable', 'unsuitable', 'unknown')",
            name="ck_destination_months_suitability",
        ),
        sa.ForeignKeyConstraint(
            ["destination_id"], ["destinations.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("destination_id", "month"),
    )

    op.create_table(
        "itineraries",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("trip_days", sa.Integer(), nullable=False),
        sa.Column("budget_npr", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("travel_month", sa.Integer(), nullable=False),
        sa.Column("estimated_total_cost_npr", sa.Numeric(precision=12, scale=2)),
        sa.Column(
            "planning_assumptions",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint("trip_days > 0", name="ck_itineraries_trip_days_positive"),
        sa.CheckConstraint("budget_npr >= 0", name="ck_itineraries_budget_nonnegative"),
        sa.CheckConstraint(
            "estimated_total_cost_npr IS NULL OR estimated_total_cost_npr >= 0",
            name="ck_itineraries_estimated_cost_nonnegative",
        ),
        sa.CheckConstraint(
            "travel_month BETWEEN 1 AND 12", name="ck_itineraries_month"
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_itineraries_user_id", "itineraries", ["user_id"])

    op.create_table(
        "itinerary_items",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("itinerary_id", sa.Integer(), nullable=False),
        sa.Column("destination_id", sa.String(length=20), nullable=False),
        sa.Column("day_number", sa.Integer(), nullable=False),
        sa.Column("position_in_day", sa.Integer(), nullable=False),
        sa.Column("visit_minutes", sa.Integer(), nullable=True),
        sa.Column("travel_minutes", sa.Integer(), nullable=True),
        sa.Column(
            "estimated_cost_npr", sa.Numeric(precision=12, scale=2), nullable=True
        ),
        sa.CheckConstraint("day_number > 0", name="ck_itinerary_items_day_positive"),
        sa.CheckConstraint(
            "position_in_day > 0", name="ck_itinerary_items_position_positive"
        ),
        sa.CheckConstraint(
            "visit_minutes IS NULL OR visit_minutes > 0",
            name="ck_itinerary_items_visit_minutes_positive",
        ),
        sa.CheckConstraint(
            "travel_minutes IS NULL OR travel_minutes >= 0",
            name="ck_itinerary_items_travel_minutes_nonnegative",
        ),
        sa.CheckConstraint(
            "estimated_cost_npr IS NULL OR estimated_cost_npr >= 0",
            name="ck_itinerary_items_cost_nonnegative",
        ),
        sa.ForeignKeyConstraint(
            ["itinerary_id"], ["itineraries.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["destination_id"], ["destinations.id"], ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "itinerary_id",
            "day_number",
            "position_in_day",
            name="uq_itinerary_item_position",
        ),
    )
    op.create_index(
        "ix_itinerary_items_itinerary_id", "itinerary_items", ["itinerary_id"]
    )
    op.create_index(
        "ix_itinerary_items_destination_id", "itinerary_items", ["destination_id"]
    )


def downgrade() -> None:
    """Drop tables in reverse foreign-key order."""

    op.drop_index("ix_itinerary_items_destination_id", table_name="itinerary_items")
    op.drop_index("ix_itinerary_items_itinerary_id", table_name="itinerary_items")
    op.drop_table("itinerary_items")
    op.drop_index("ix_itineraries_user_id", table_name="itineraries")
    op.drop_table("itineraries")
    op.drop_table("destination_months")
    op.drop_index("ix_destinations_category", table_name="destinations")
    op.drop_index("ix_destinations_active_province", table_name="destinations")
    op.drop_table("destinations")
    op.drop_table("users")
