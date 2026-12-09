"""Ordered destination stop and historical cost/time snapshots."""

from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKey, Integer, Numeric, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ItineraryItem(Base):
    """A destination assigned to a day, with estimates captured at planning time."""

    __tablename__ = "itinerary_items"
    __table_args__ = (
        CheckConstraint("day_number > 0", name="ck_itinerary_items_day_positive"),
        CheckConstraint(
            "position_in_day > 0", name="ck_itinerary_items_position_positive"
        ),
        CheckConstraint(
            "visit_minutes IS NULL OR visit_minutes > 0",
            name="ck_itinerary_items_visit_minutes_positive",
        ),
        CheckConstraint(
            "travel_minutes IS NULL OR travel_minutes >= 0",
            name="ck_itinerary_items_travel_minutes_nonnegative",
        ),
        CheckConstraint(
            "estimated_cost_npr IS NULL OR estimated_cost_npr >= 0",
            name="ck_itinerary_items_cost_nonnegative",
        ),
        UniqueConstraint(
            "itinerary_id",
            "day_number",
            "position_in_day",
            name="uq_itinerary_item_position",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    itinerary_id: Mapped[int] = mapped_column(
        ForeignKey("itineraries.id", ondelete="CASCADE"), nullable=False, index=True
    )
    destination_id: Mapped[str] = mapped_column(
        ForeignKey("destinations.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    day_number: Mapped[int] = mapped_column(Integer, nullable=False)
    position_in_day: Mapped[int] = mapped_column(Integer, nullable=False)
    visit_minutes: Mapped[int | None] = mapped_column(Integer)
    travel_minutes: Mapped[int | None] = mapped_column(Integer)
    estimated_cost_npr: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
