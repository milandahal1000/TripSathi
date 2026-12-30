from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import select

from catalog import DESTINATION_ID, PUBLISHED, destinations, prices, route_legs

Interest = Literal[
    "hiking",
    "trekking",
    "nature",
    "wildlife",
    "culture",
    "heritage",
    "pilgrimage",
    "adventure",
    "food",
]


class TripRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    origin: str = Field(pattern=r"\S", max_length=80)
    days: int = Field(strict=True, ge=1, le=30)
    party_size: int = Field(strict=True, ge=1, le=20)
    budget_npr: int = Field(strict=True, ge=1, le=10_000_000)
    interests: list[Interest] = Field(min_length=1, max_length=9)
    preferences: str = Field(default="", max_length=300, exclude=True, repr=False)
    destination_id: str | None = Field(default=None, pattern=DESTINATION_ID)

    @field_validator("interests")
    @classmethod
    def unique_interests(cls, values):
        if len(set(values)) != len(values):
            raise ValueError("Duplicate interests")
        return values


class StopEdit(BaseModel):
    model_config = ConfigDict(extra="forbid")

    place_id: str = Field(pattern=r"^N[0-9]{2}$")
    action: Literal["fit", "replace", "extend"]
    ticket_id: Literal["A01", "A02", "A03"] | None = None


class ItineraryRequest(TripRequest):
    destination_id: str = Field(pattern=DESTINATION_ID)
    outbound: Literal["default", "private_car"] = "default"
    entry_id: str | None = Field(default=None, pattern=r"^A[0-9]{2}$")
    early_buses: bool = Field(default=False, strict=True)
    stops: list[StopEdit] = Field(default_factory=list, max_length=4)


def validate_trip(connection, trip: TripRequest):
    if trip.origin.strip().casefold() != "kathmandu":
        raise HTTPException(422, "Only departures from Kathmandu are supported.")
    origin = "Kathmandu"
    destination = None
    if trip.destination_id:
        destination = connection.scalar(
            select(destinations.c.name).where(
                PUBLISHED, destinations.c.id == trip.destination_id
            )
        )
        if not destination:
            raise HTTPException(404, "This destination is no longer available.")

    legs = route_legs.c
    routes = (
        select(prices.c.destination_id, legs.origin, legs.endpoint)
        .join_from(route_legs, prices, legs.transport_id == prices.c.id)
        .join(destinations, prices.c.destination_id == destinations.c.id)
        .where(legs.position == 1, PUBLISHED)
    )
    if trip.destination_id:
        routes = routes.where(prices.c.destination_id == trip.destination_id)
    options = connection.execute(routes).all()
    available = sorted({ref for ref, start, _ in options if start == origin})
    if not available:
        raise HTTPException(422, "No outbound route is listed for this trip.")

    warning = None
    has_return = any(end == origin for _, _, end in options)
    if trip.destination_id == "D09" and any(
        end == "Pokhara" and start == "Kimche" for _, start, end in options
    ):
        has_return = bool(
            connection.scalar(
                select(legs.transport_id).where(
                    legs.transport_id == "T16",
                    legs.origin == "Pokhara",
                    legs.endpoint == origin,
                )
            )
        )
    if destination and not has_return:
        warning = (
            "No separate return route is listed. Confirm the return journey and fare."
        )
    return {
        **trip.model_dump(exclude={"origin"}),
        "origin": origin,
        "destination": destination,
        "available_ids": available,
        "warning": warning,
    }
