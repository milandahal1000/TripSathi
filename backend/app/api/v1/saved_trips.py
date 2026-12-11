"""Save a server-verified preview and reopen a traveler's historical itinerary."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert

from app.api.dependencies import DbSession, get_current_user
from app.api.v1.itineraries import calculate_itinerary
from app.models import Destination, Itinerary, ItineraryItem, User
from app.schemas.saved_trips import (
    HistoricalStop,
    SaveTrip,
    TripCard,
    TripDetail,
    TripPage,
    TripSummary,
)
from app.services.routing.openrouteservice import OpenRouteService, get_routing_service

router = APIRouter(prefix="/itineraries", tags=["saved itineraries"])
Owner = Annotated[User, Depends(get_current_user)]


def previous_save(row: Itinerary, payload: SaveTrip) -> TripSummary:
    snapshot = row.planning_assumptions
    if (
        row.title != payload.title
        or snapshot.get("preview_hash") != payload.preview_hash
        or snapshot.get("inputs") != payload.trip.model_dump(mode="json")
        or snapshot.get("start_name") != payload.start_name
    ):
        raise HTTPException(
            409, "This save has already been used for a different trip."
        )
    return TripSummary.model_validate(row)


@router.post("", status_code=201)
def save_trip(
    payload: SaveTrip,
    request: Request,
    db: DbSession,
    user: Owner,
    routing: Annotated[OpenRouteService, Depends(get_routing_service)],
) -> TripSummary:
    prior = select(Itinerary).where(
        Itinerary.user_id == user.id, Itinerary.save_key == payload.save_key
    )
    existing = db.scalar(prior)
    if existing is not None:
        return previous_save(existing, payload)
    plan = calculate_itinerary(payload.trip, request, db, routing)
    if plan.fingerprint() != payload.preview_hash:
        raise HTTPException(
            409, "The plan has changed. Generate it again before saving."
        )
    if plan.status == "infeasible":
        raise HTTPException(
            422, "Choose a plan with at least one scheduled stop to save."
        )
    new_id = db.scalar(
        insert(Itinerary)
        .values(
            user_id=user.id,
            save_key=payload.save_key,
            title=payload.title,
            trip_days=len(plan.days),
            travel_month=payload.trip.profile.travel_month,
            budget_npr=plan.original_budget_npr,
            estimated_total_cost_npr=plan.estimated_total_npr,
            planning_assumptions={
                "inputs": payload.trip.model_dump(mode="json"),
                "plan": plan.model_dump(mode="json"),
                "start_name": payload.start_name,
                "preview_hash": payload.preview_hash,
            },
        )
        .on_conflict_do_nothing(constraint="uq_itineraries_user_save_key")
        .returning(Itinerary.id)
    )
    if new_id is None:
        # A concurrent retry already saved this preview.
        return previous_save(db.scalars(prior).one(), payload)
    db.add_all(
        ItineraryItem(
            itinerary_id=new_id,
            destination_id=stop.destination_id,
            day_number=day.number,
            position_in_day=pos,
            visit_minutes=stop.visit_minutes,
            travel_minutes=stop.travel_minutes,
        )
        for day in plan.days
        for pos, stop in enumerate(day.stops, 1)
    )
    db.flush()
    saved = TripSummary.model_validate(db.get(Itinerary, new_id))
    db.commit()
    return saved


@router.get("")
def list_trips(
    db: DbSession,
    user: Owner,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> TripPage:
    # Do not load the full per-day geometry into a list of trip summaries.
    columns = [getattr(Itinerary, name) for name in TripSummary.model_fields]
    first_stop = Itinerary.planning_assumptions["plan"]["days"][0]["stops"][0][
        "name"
    ].astext
    columns.append(first_stop.label("first_stop"))
    rows = (
        db.execute(
            select(*columns)
            .where(Itinerary.user_id == user.id)
            .order_by(Itinerary.id.desc())
            .offset(offset)
            .limit(limit + 1)
        )
        .mappings()
        .all()
    )
    return TripPage(
        items=[TripCard.model_validate(row) for row in rows[:limit]],
        has_more=len(rows) > limit,
    )


@router.get("/{trip_id}")
def get_trip(trip_id: int, db: DbSession, user: Owner) -> TripDetail:
    row = db.scalar(
        select(Itinerary).where(Itinerary.id == trip_id, Itinerary.user_id == user.id)
    )
    if row is None:
        raise HTTPException(404, "Saved trip not found.")
    snapshot = row.planning_assumptions
    legacy = []
    if not snapshot.get("plan"):
        records = db.execute(
            select(
                Destination.name_en.label("name"),
                ItineraryItem.day_number,
                ItineraryItem.visit_minutes,
                ItineraryItem.travel_minutes,
            )
            .join(Destination, ItineraryItem.destination_id == Destination.id)
            .where(ItineraryItem.itinerary_id == trip_id)
            .order_by(ItineraryItem.day_number, ItineraryItem.position_in_day)
        ).mappings()
        legacy = [HistoricalStop.model_validate(record) for record in records]
    return TripDetail(
        **TripSummary.model_validate(row).model_dump(),
        start_name=snapshot.get("start_name"),
        plan=snapshot.get("plan"),
        historical_stops=legacy,
    )


@router.delete("/{trip_id}", status_code=204)
def delete_trip(trip_id: int, db: DbSession, user: Owner) -> Response:
    removed = db.scalar(
        delete(Itinerary)
        .where(Itinerary.id == trip_id, Itinerary.user_id == user.id)
        .returning(Itinerary.id)
    )
    if removed is None:
        raise HTTPException(404, "Saved trip not found.")
    db.commit()
    return Response(status_code=204)
