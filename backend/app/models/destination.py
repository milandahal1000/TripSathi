"""Destination catalog records with provenance and planning metadata."""

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column, query_expression
from sqlalchemy.sql import expression

from app.db.base import Base


class Destination(Base):
    """A place and the evidence/assumptions used to describe it."""

    __tablename__ = "destinations"
    __table_args__ = (
        CheckConstraint(
            "latitude IS NULL OR latitude BETWEEN -90 AND 90",
            name="ck_destinations_latitude_range",
        ),
        CheckConstraint(
            "longitude IS NULL OR longitude BETWEEN -180 AND 180",
            name="ck_destinations_longitude_range",
        ),
        CheckConstraint(
            "estimated_daily_cost_npr IS NULL OR estimated_daily_cost_npr >= 0",
            name="ck_destinations_daily_cost_nonnegative",
        ),
        CheckConstraint(
            "visit_duration_minutes IS NULL OR visit_duration_minutes > 0",
            name="ck_destinations_visit_duration_positive",
        ),
        CheckConstraint(
            "typical_stay_days IS NULL OR typical_stay_days > 0",
            name="ck_destinations_stay_days_positive",
        ),
        CheckConstraint(
            "data_status IN ('verified', 'partly_verified', 'approximate', 'unknown')",
            name="ck_destinations_data_status",
        ),
        Index("ix_destinations_active_province", "is_active", "province"),
        Index("ix_destinations_category", "category"),
    )

    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    name_en: Mapped[str] = mapped_column(String(200), nullable=False)
    name_ne: Mapped[str | None] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text)
    region: Mapped[str | None] = mapped_column(String(120))
    district: Mapped[str | None] = mapped_column(String(120))
    province: Mapped[str | None] = mapped_column(String(120))
    latitude: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))
    longitude: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))
    altitude_m: Mapped[int | None] = mapped_column(Integer)
    location: Mapped[str | None] = mapped_column(String(255))
    category: Mapped[str | None] = mapped_column(String(100))
    tags: Mapped[list[str]] = mapped_column(
        ARRAY(String(80)),
        nullable=False,
        default=list,
        server_default=text("'{}'::varchar[]"),
    )
    difficulty: Mapped[str | None] = mapped_column(String(40))
    estimated_daily_cost_npr: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    visit_duration_minutes: Mapped[int | None] = mapped_column(Integer)
    typical_stay_days: Mapped[int | None] = mapped_column(SmallInteger)
    daily_budget_tier: Mapped[str | None] = mapped_column(String(20))
    nearest_transport_hub: Mapped[str | None] = mapped_column(String(200))
    travel_from_kathmandu: Mapped[str | None] = mapped_column(Text)
    source_reference: Mapped[str | None] = mapped_column(Text)
    source_url: Mapped[str | None] = mapped_column(Text)
    source_retrieved_at: Mapped[date | None] = mapped_column(Date)
    source_license: Mapped[str | None] = mapped_column(Text)
    cost_assumption: Mapped[str | None] = mapped_column(Text)
    data_status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="unknown", server_default="unknown"
    )
    verified_fields: Mapped[list[str]] = mapped_column(
        ARRAY(String(80)),
        nullable=False,
        default=list,
        server_default=text("'{}'::varchar[]"),
    )
    notes: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=expression.true()
    )
    planning_seed_applied: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=expression.false()
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    # Populated only by public catalog queries, without changing the stored record.
    planning_months: Mapped[list[int] | None] = query_expression()
