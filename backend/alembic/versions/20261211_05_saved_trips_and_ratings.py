"""Add retry-safe itinerary saves and owner-scoped 0–5 star ratings."""

import sqlalchemy as sa

from alembic import op

revision = "20261211_05"
down_revision = "20261210_04"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("itineraries", sa.Column("save_key", sa.Uuid(), nullable=True))
    op.create_unique_constraint(
        "uq_itineraries_user_save_key", "itineraries", ["user_id", "save_key"]
    )
    op.create_table(
        "ratings",
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column(
            "destination_id",
            sa.String(20),
            sa.ForeignKey("destinations.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("stars", sa.SmallInteger(), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint("stars BETWEEN 0 AND 5", name="ck_ratings_stars"),
    )


def downgrade():
    op.drop_table("ratings")
    op.drop_constraint("uq_itineraries_user_save_key", "itineraries", type_="unique")
    op.drop_column("itineraries", "save_key")
