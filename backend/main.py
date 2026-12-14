import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Path, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import select, text
from sqlalchemy.exc import SQLAlchemyError

from admin import router as admin_router
from auth import PASSWORD_HINT
from auth import router as auth_router
from catalog import (
    DESTINATION_ID,
    PUBLISHED,
    destination_details,
    destinations,
    nearby_for,
    planning_options,
    published_destinations,
)
from database import database_engine
from itinerary import ENTRY, build_plan
from minilm import MiniLM
from recommendations import catalog_profiles, destination_text, rank
from revisions import budget_help, revised_plan
from trips import ItineraryRequest, TripRequest, validate_trip

engine = database_engine()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app):
    try:
        model = MiniLM()
    except OSError:
        model = None
        logger.warning(
            "MiniLM unavailable. Run python minilm.py and restart for AI ranking."
        )
    if model:
        try:
            with engine.connect() as connection:
                profiles = catalog_profiles(connection)
            for place in profiles.values():
                model.destination(destination_text(place))
        except SQLAlchemyError:
            logger.warning("Catalog unavailable at startup. Will retry on request.")
    app.state.model = model
    yield


app = FastAPI(title="TripSathi", lifespan=lifespan)
app.state.engine = engine
app.include_router(auth_router)
app.include_router(admin_router)


@app.get("/api/health")
def health(response: Response) -> dict[str, str]:
    response.headers["Cache-Control"] = "no-store"
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError:
        response.status_code = 503
        return {"api": "ok", "database": "unavailable"}
    return {"api": "ok", "database": "ok"}


@app.get("/api/destinations")
def list_destinations() -> list[dict]:
    try:
        with engine.connect() as connection:
            rows = connection.execute(
                published_destinations().order_by(destinations.c.id)
            )
            return [dict(row) for row in rows.mappings()]
    except SQLAlchemyError:
        raise HTTPException(503, "Catalog unavailable") from None


@app.get("/api/destinations/{destination_id}")
def get_destination(destination_id: str = Path(pattern=DESTINATION_ID)) -> dict:
    try:
        with engine.connect() as connection:
            destination = destination_details(connection, destination_id)
    except SQLAlchemyError:
        raise HTTPException(503, "Catalog unavailable") from None
    if destination is None:
        raise HTTPException(404, "Destination not found")
    return destination


@app.get("/api/destinations/{destination_id}/cover")
def get_cover(destination_id: str = Path(pattern=DESTINATION_ID)):
    try:
        with engine.connect() as connection:
            image = connection.scalar(
                select(destinations.c.cover).where(
                    PUBLISHED, destinations.c.id == destination_id
                )
            )
    except SQLAlchemyError:
        raise HTTPException(503, "Catalog unavailable") from None
    if not image:
        raise HTTPException(404, "Cover not found")
    return Response(
        image, media_type="image/jpeg", headers={"Cache-Control": "no-store"}
    )


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    # FastAPI's default errors include the submitted preference text.
    messages = {
        "district": "Enter a district up to 100 characters.",
        "hub": "Enter a planning hub up to 100 characters.",
        "cover": "Choose a JPEG, PNG or WebP photo up to 5 MB.",
        "description": "Enter a description of up to 2,000 characters.",
        "access": "Enter directions of up to 1,000 characters.",
        "notes": "Enter price notes of up to 1,000 characters.",
        "source_url": "Enter a valid HTTP or HTTPS source link.",
        "checked_on": "Choose a source date up to today.",
        "tags": "Choose at least one distinct interest.",
        "low": "Enter a whole NPR amount from 0 to 10,000,000.",
        "high": "Enter a whole NPR amount from 0 to 10,000,000.",
        "email": "Enter a valid email address.",
        "name": "Enter a name up to 80 characters.",
        "password": PASSWORD_HINT
        if request.url.path.endswith("/register")
        else "Enter your password.",
        "new_password": PASSWORD_HINT,
        "current_password": "Enter your current password.",
        "confirm": "Confirm that you want to delete your account.",
        "credential": "Please retry Google sign-in.",
        "origin": "Enter a starting city.",
        "days": "Choose a trip length of 1–30 whole days.",
        "party_size": "Enter 1–20 travelers.",
        "budget_npr": "Enter a whole group budget of NPR 1–10,000,000.",
        "interests": "Choose at least one interest, without duplicates.",
        "preferences": "Keep your preferences within 300 characters.",
        "destination_id": "Choose a valid destination.",
        "outbound": "Choose a listed outbound transport option.",
        "entry_id": "Choose an admission rate for this destination.",
        "stops": "Choose a valid nearby stop, ticket and schedule option.",
    }
    location = exc.errors()[0]["loc"]
    field = location[1] if len(location) > 1 else None
    detail = messages.get(field, "Invalid request.")
    if field == "name" and request.url.path.startswith("/api/auth/admin/destinations"):
        detail = "Enter a destination name up to 120 characters."
    if request.url.path.startswith("/api/auth/admin/prices/") and field is None:
        detail = (
            "Check the evidence and price range. Quotes must have both amounts blank."
        )
    return JSONResponse(status_code=422, content={"detail": detail})


@app.post("/api/trip-requests/validate")
def check_trip(trip: TripRequest) -> dict:
    try:
        with engine.connect() as connection:
            return validate_trip(connection, trip)
    except SQLAlchemyError:
        raise HTTPException(503, "Catalog unavailable") from None


@app.post("/api/recommendations")
def recommend(trip: TripRequest) -> dict:
    if trip.destination_id is not None:
        raise HTTPException(
            422, "Remove the selected destination to get recommendations."
        )
    try:
        with engine.connect() as connection:
            checked = validate_trip(connection, trip)
            profiles = catalog_profiles(connection, checked["available_ids"])
            options = planning_options(connection, checked["available_ids"])
    except SQLAlchemyError:
        raise HTTPException(503, "Catalog unavailable") from None
    estimates = {
        ref: build_plan(trip, ref, items)["summary"] for ref, items in options.items()
    }
    return {
        **checked,
        "rankings": rank(trip, profiles, app.state.model),
        "estimates": estimates,
    }


@app.post("/api/itineraries")
def itinerary(trip: ItineraryRequest) -> dict:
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
    try:
        with engine.connect() as connection:
            checked = validate_trip(connection, trip)
            options = planning_options(connection, [trip.destination_id])
            places = nearby_for(connection, trip.destination_id)
            plan = revised_plan(trip, options[trip.destination_id], places)
            others = []
            if (plan["summary"]["high"] or 0) > trip.budget_npr:
                others = (
                    connection.execute(
                        published_destinations().where(
                            destinations.c.id != trip.destination_id
                        )
                    )
                    .mappings()
                    .all()
                )
                options.update(planning_options(connection, [p["id"] for p in others]))
    except SQLAlchemyError:
        raise HTTPException(503, "Catalog unavailable") from None
    plan["budget_help"] = budget_help(trip, plan, options, others)
    return {**checked, "plan": plan}
