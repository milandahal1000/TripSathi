"""A user's trip plan and its planning assumptions."""

from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Itinerary(Base):
    """Saved trip context and reproducible cost/planning assumptions."""

    __tablename__ = "itineraries"
    __table_args__ = (
        UniqueConstraint("user_id", "save_key", name="uq_itineraries_user_save_key"),
        CheckConstraint("trip_days > 0", name="ck_itineraries_trip_days_positive"),
        CheckConstraint("budget_npr >= 0", name="ck_itineraries_budget_nonnegative"),
        CheckConstraint(
            "estimated_total_cost_npr IS NULL OR estimated_total_cost_npr >= 0",
            name="ck_itineraries_estimated_cost_nonnegative",
        ),
        CheckConstraint("travel_month BETWEEN 1 AND 12", name="ck_itineraries_month"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    save_key: Mapped[UUID | None] = mapped_column()
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    trip_days: Mapped[int] = mapped_column(Integer, nullable=False)
    budget_npr: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    travel_month: Mapped[int] = mapped_column(Integer, nullable=False)
    estimated_total_cost_npr: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    planning_assumptions: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb")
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
