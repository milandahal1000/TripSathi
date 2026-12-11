"""Generate a transient itinerary from the current traveler's ranked selection."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.api.v1.recommendations import current_recommendations
from app.db.session import get_db
from app.models import Destination
from app.schemas.itineraries import (
    GeneratedItinerary,
    ItineraryRequest,
    ItineraryResult,
    Omission,
    StartingPlace,
)
from app.services.itineraries.generate import generate
from app.services.itineraries.places import find_starting_places
from app.services.itineraries.planner import Stop
from app.services.routing.openrouteservice import OpenRouteService, get_routing_service

router = APIRouter(prefix="/itineraries", tags=["itineraries"])


@router.get("/starting-places", dependencies=[Depends(get_current_user)])
def starting_places(
    q: Annotated[str, Query(min_length=2, max_length=120)],
    db: Annotated[Session, Depends(get_db)],
) -> list[StartingPlace]:
    return find_starting_places(q, db)


@router.post("/generate", dependencies=[Depends(get_current_user)])
def generate_itinerary(
    payload: ItineraryRequest,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    routing: Annotated[OpenRouteService, Depends(get_routing_service)],
) -> GeneratedItinerary:
    plan = calculate_itinerary(payload, request, db, routing)
    return GeneratedItinerary(**plan.model_dump(), preview_hash=plan.fingerprint())


def calculate_itinerary(
    payload: ItineraryRequest, request: Request, db: Session, routing: OpenRouteService
) -> ItineraryResult:
    ranked = current_recommendations(payload.profile, request, db)
    scores = {row.destination_id: row.score for row in ranked.results}
    ids = [v.destination_id for v in payload.visits]
    active = {
        d.id: d
        for d in db.scalars(
            select(Destination).where(Destination.id.in_(ids), Destination.is_active)
        )
    }
    stops = []
    omissions = []
    for visit in payload.visits:
        key = visit.destination_id
        destination = active.get(key)
        if destination is None or key not in scores:
            reason = (
                "This destination is unavailable or ineligible for the selected "
                "month and recommendation profile."
            )
        elif destination.latitude is None or destination.longitude is None:
            reason = "Destination coordinates are unavailable."
        elif visit.visit_minutes is None and destination.visit_duration_minutes is None:
            reason = "Enter a planned visit duration. The catalog has no estimate."
        else:
            stops.append(
                Stop(
                    key,
                    destination.name_en,
                    (float(destination.longitude), float(destination.latitude)),
                    visit.visit_minutes or destination.visit_duration_minutes,
                    scores[key],
                    "traveler" if visit.visit_minutes else "catalog",
                )
            )
            continue
        omissions.append(
            Omission(
                destination_id=key,
                name=destination.name_en if destination else None,
                reason=reason,
            )
        )
    return generate(payload, stops, omissions, routing)
