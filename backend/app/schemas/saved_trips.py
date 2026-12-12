from datetime import datetime
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.schemas.itineraries import ItineraryRequest, ItineraryResult

Title = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)
]


class SaveTrip(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: Title
    start_name: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)
    ]
    save_key: UUID
    preview_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    trip: ItineraryRequest


class TripSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    trip_days: int
    travel_month: int
    budget_npr: Decimal
    estimated_total_cost_npr: Decimal | None
    created_at: datetime


class TripCard(TripSummary):
    first_stop: str | None = None


class TripPage(BaseModel):
    items: list[TripCard]
    has_more: bool


class HistoricalStop(BaseModel):
    name: str
    day_number: int
    visit_minutes: int | None
    travel_minutes: int | None


class TripDetail(TripSummary):
    start_name: str | None
    plan: ItineraryResult | None
    historical_stops: list[HistoricalStop]
