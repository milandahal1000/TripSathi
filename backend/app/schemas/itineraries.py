"""Inputs and transient results for a single itinerary generation."""

from decimal import Decimal
from hashlib import sha256
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.recommendations import Money, TravelerProfile
from app.services.routing.openrouteservice import Coordinate


class StartingPlace(BaseModel):
    id: str
    name: str
    area: str
    coordinates: Coordinate
    exact_match: bool


class SelectedVisit(BaseModel):
    model_config = ConfigDict(extra="forbid")
    destination_id: str = Field(min_length=1, max_length=20)
    visit_minutes: int | None = Field(default=None, gt=0, le=1440, strict=True)


class ItineraryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    profile: TravelerProfile
    origin: Coordinate
    daily_limit_minutes: int = Field(default=480, gt=0, le=1440, strict=True)
    daily_allowance_npr: Money
    visits: list[SelectedVisit] = Field(min_length=1, max_length=20)

    @model_validator(mode="after")
    def validate_trip(self) -> Self:
        if self.profile.travel_month is None:
            raise ValueError(
                "Choose a travel month to check seasonality for this itinerary."
            )
        if self.profile.trip_days > 31:
            raise ValueError("Generate at most 31 days per itinerary.")
        if len({v.destination_id for v in self.visits}) != len(self.visits):
            raise ValueError("Select each destination once.")
        return self


class PlannedStop(BaseModel):
    destination_id: str
    name: str
    coordinates: Coordinate
    visit_minutes: int
    duration_source: Literal["traveler", "catalog"]
    travel_minutes: int
    distance_metres: int
    fit_score: float


class PlannedDay(BaseModel):
    number: int
    start: Coordinate
    stops: list[PlannedStop]
    travel_minutes: int
    visit_minutes: int
    distance_metres: int
    estimated_cost_npr: Decimal
    route_line: tuple[Coordinate, ...] = ()


class Omission(BaseModel):
    destination_id: str
    name: str | None = None
    reason: str


class ItineraryResult(BaseModel):
    status: Literal["complete", "partial", "infeasible"]
    days: list[PlannedDay]
    unassigned: list[Omission]
    original_budget_npr: Decimal
    estimated_total_npr: Decimal
    expense_assumption: str = (
        "Your daily allowance covers food, lodging, transport and fees "
        "on every trip day."
    )
    daily_limit_minutes: int
    total_visit_minutes: int
    total_travel_minutes: int
    total_distance_metres: int
    routing_messages: list[str]

    def fingerprint(self) -> str:
        return sha256(self.model_dump_json().encode()).hexdigest()


class GeneratedItinerary(ItineraryResult):
    preview_hash: str
