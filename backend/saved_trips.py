"""Private copies of server-built itineraries, independent of later catalog edits."""

import json
from hashlib import sha256
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Path, Request
from fastapi.encoders import jsonable_encoder
from sqlalchemy import Connection, select
from sqlalchemy.dialects.postgresql import insert

from accounts import saved_trips
from auth import check_request, current, database
from catalog import nearby_for, planning_options
from itinerary import ENTRY
from revisions import revised_plan
from trips import ItineraryRequest, validate_trip

router = APIRouter(prefix="/api/auth/trips", dependencies=[Depends(check_request)])
Version = Annotated[str, Path(pattern=r"^[a-f0-9]{64}$")]


def build_itinerary(connection, trip):
    if trip.entry_id and (
        trip.destination_id not in ENTRY
        or trip.entry_id not in ENTRY[trip.destination_id][1]
    ):
        raise HTTPException(
            422, "This admission rate does not apply to this destination."
        )
    car = trip.outbound == "private_car"
    if (car or trip.early_buses) and trip.destination_id != "D02":
        raise HTTPException(
            422, "These transport options are only available for Sauraha."
        )
    if car and trip.early_buses:
        raise HTTPException(422, "Choose either the car or the early buses.")
    checked = validate_trip(connection, trip)
    options = planning_options(connection, [trip.destination_id])
    places = nearby_for(connection, trip.destination_id)
    plan = revised_plan(trip, options[trip.destination_id], places)
    return checked, options, plan


def snapshot(checked, plan):
    # Exclude live suggestions. TripRequest already excludes free-text preferences.
    details = {
        key: value
        for key, value in plan.items()
        if key not in ("nearby", "budget_help")
    }
    data = jsonable_encoder({**checked, "plan": details})
    version = sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()
    return version, data


def owner(request: Request):
    with database(request) as connection:
        account = current(connection, request, lock=request.method != "GET")
        if not account:
            raise HTTPException(401, "Sign in to see your saved trips.")
        yield connection, account.id


Owner = Annotated[tuple[Connection, UUID], Depends(owner, scope="function")]


@router.post("/{version}")
def save_trip(version: Version, trip: ItineraryRequest, db: Owner):
    connection, account_id = db
    checked, _, plan = build_itinerary(connection, trip)
    if not plan["days"]:
        raise HTTPException(422, "Only scheduled trips can be saved.")
    actual, data = snapshot(checked, plan)
    if actual != version:
        raise HTTPException(
            409, "Trip details have changed. Rebuild the plan before saving."
        )
    connection.execute(
        insert(saved_trips)
        .values(account_id=account_id, version=version, itinerary=data)
        .on_conflict_do_nothing()
    )
    return {"version": version}


@router.get("")
def list_trips(db: Owner):
    connection, account_id = db
    trips = saved_trips.c
    data = trips.itinerary
    rows = connection.execute(
        select(
            trips.version,
            trips.saved_at,
            data["destination_id"].as_string().label("destination_id"),
            data["destination"].as_string().label("destination"),
            data["days"].as_integer().label("days"),
            data["party_size"].as_integer().label("party_size"),
            data["plan"]["summary"].label("summary"),
        )
        .where(trips.account_id == account_id)
        .order_by(trips.saved_at.desc())
    )
    return [dict(row) for row in rows.mappings()]


@router.get("/{version}")
def get_trip(version: Version, db: Owner):
    connection, account_id = db
    trips = saved_trips.c
    row = connection.execute(
        select(trips.saved_at, trips.itinerary).where(
            trips.account_id == account_id, trips.version == version
        )
    ).first()
    if not row:
        raise HTTPException(404, "Saved trip not found.")
    return {**row.itinerary, "saved_at": row.saved_at}


@router.delete("/{version}")
def remove_trip(version: Version, db: Owner):
    connection, account_id = db
    trips = saved_trips.c
    deleted = connection.execute(
        saved_trips.delete().where(
            trips.account_id == account_id, trips.version == version
        )
    )
    if not deleted.rowcount:
        raise HTTPException(404, "Saved trip not found.")
    return {"removed": True}
