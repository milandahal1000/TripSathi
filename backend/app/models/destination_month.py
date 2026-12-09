"""Month-by-month destination suitability and its evidence."""

from datetime import date

from sqlalchemy import (
    CheckConstraint,
    Date,
    ForeignKey,
    SmallInteger,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class DestinationMonth(Base):
    """Season evidence for one destination and calendar month."""

    __tablename__ = "destination_months"
    __table_args__ = (
        CheckConstraint("month BETWEEN 1 AND 12", name="ck_destination_months_month"),
        CheckConstraint(
            "suitability IN ('suitable', 'unsuitable', 'unknown')",
            name="ck_destination_months_suitability",
        ),
    )

    destination_id: Mapped[str] = mapped_column(
        ForeignKey("destinations.id", ondelete="CASCADE"), primary_key=True
    )
    month: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    suitability: Mapped[str] = mapped_column(
        String(16), nullable=False, default="unknown", server_default="unknown"
    )
    source_reference: Mapped[str | None] = mapped_column(Text)
    source_url: Mapped[str | None] = mapped_column(Text)
    source_retrieved_at: Mapped[date | None] = mapped_column(Date)
    evidence_notes: Mapped[str | None] = mapped_column(Text)
