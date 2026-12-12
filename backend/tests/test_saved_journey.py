"""Authenticated HTTP and PostgreSQL regression against a disposable seeded stack."""

import json
import os
from concurrent.futures import ThreadPoolExecutor
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, delete, func, select
from sqlalchemy.orm import Session

from app.models import ItineraryItem, Rating, User

API = os.getenv("TRIPSATHI_TEST_API")
pytestmark = pytest.mark.skipif(
    not API, reason="Requires an isolated seeded HTTP/PostgreSQL stack"
)


def call(method, path, token=None, body=None, *, expected=200):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = Request(
        f"{API}{path}",
        data=json.dumps(body).encode() if body is not None else None,
        method=method,
        headers=headers,
    )
    try:
        res = urlopen(req, timeout=20)
    except HTTPError as exc:
        res = exc
    with res:
        assert res.status == expected, (method, path, res.status)
        return json.load(res) if res.status != 204 else None


@pytest.fixture
def travelers():
    engine = create_engine(os.environ["DATABASE_URL"])
    emails = []
    tokens = []
    try:
        for _ in range(2):
            email = f"phase4-{uuid4().hex}@example.test"
            password = f"Test!9{uuid4().hex}"
            call(
                "POST",
                "/auth/register",
                body={
                    "display_name": "QA traveler",
                    "email": email,
                    "password": password,
                },
                expected=201,
            )
            emails.append(email)
            tokens.append(
                call(
                    "POST",
                    "/auth/login",
                    body={"identifier": email, "password": password},
                )["access_token"]
            )
        yield *tokens, engine
    finally:
        with engine.begin() as db:
            db.execute(delete(User).where(User.email.in_(emails)))
        engine.dispose()


def test_save_reopen_delete_and_edit_star_ratings(travelers):
    owner, other, engine = travelers
    profile = {
        "budget_min_npr": 0,
        "budget_max_npr": 50000,
        "trip_days": 2,
        "travel_month": 4,
        "interests": ["trekking"],
    }

    def current_rating(token):
        results = call("POST", "/recommendations", token, profile)["results"]
        return next(r["your_rating"] for r in results if r["destination_id"] == "D048")

    rating = {"destination_id": "D048", "stars": 0}
    assert current_rating(owner) is None
    call("POST", "/ratings", body=rating, expected=401)
    for value in (0, 5):
        assert (
            call("POST", "/ratings", owner, {**rating, "stars": value})["stars"]
            == value
        )
        assert current_rating(owner) == value
    assert current_rating(other) is None
    call("POST", "/ratings", other, rating)
    call("POST", "/ratings", other, {**rating, "stars": 6}, expected=422)
    call("POST", "/ratings", other, {**rating, "user_id": 1}, expected=422)
    assert current_rating(owner) == 5
    trip = {
        "profile": profile,
        "origin": [82.0833, 29.5333],
        "daily_limit_minutes": 480,
        "daily_allowance_npr": "2500",
        "visits": [
            {"destination_id": "D048", "visit_minutes": 90},
            {"destination_id": "D055"},
        ],
    }
    preview = call("POST", "/itineraries/generate", owner, trip)
    assert preview["status"] == "partial" and not preview["days"][1]["stops"]
    payload = {
        "title": "Rara test",
        "start_name": "Rara Lake",
        "save_key": str(uuid4()),
        "preview_hash": preview["preview_hash"],
        "trip": trip,
    }
    call("POST", "/itineraries", body=payload, expected=401)
    call(
        "POST",
        "/itineraries",
        owner,
        {**payload, "preview_hash": "0" * 64},
        expected=409,
    )
    changed_trip = {**trip, "daily_allowance_npr": "2400"}
    call("POST", "/itineraries", owner, {**payload, "trip": changed_trip}, expected=409)
    over_budget = {**trip, "daily_allowance_npr": "25001"}
    infeasible = call("POST", "/itineraries/generate", owner, over_budget)
    assert infeasible["status"] == "infeasible"
    call(
        "POST",
        "/itineraries",
        owner,
        {**payload, "trip": over_budget, "preview_hash": infeasible["preview_hash"]},
        expected=422,
    )
    with ThreadPoolExecutor(max_workers=2) as pool:
        saved = list(
            pool.map(
                lambda _: call("POST", "/itineraries", owner, payload, expected=201),
                range(2),
            )
        )
    assert saved[0]["id"] == saved[1]["id"]
    path = f"/itineraries/{saved[0]['id']}"
    assert call("GET", "/itineraries", other)["items"] == []
    call("GET", path, other, expected=404)
    call("DELETE", path, other, expected=404)
    call(
        "POST", "/itineraries", owner, {**payload, "title": "Other trip"}, expected=409
    )
    listed = call("GET", "/itineraries", owner)["items"]
    assert len(listed) == 1 and listed[0]["first_stop"] == "Rara Lake"
    detail = call("GET", path, owner)
    assert detail["plan"] == {k: v for k, v in preview.items() if k != "preview_hash"}
    assert float(detail["estimated_total_cost_npr"]) == 5000
    with Session(engine) as db:
        user_id = call("GET", "/auth/me", owner)["id"]
        assert (
            db.scalar(
                select(func.count())
                .select_from(Rating)
                .where(Rating.user_id == user_id)
            )
            == 1
        )
        items = select(ItineraryItem).where(ItineraryItem.itinerary_id == detail["id"])
        assert [
            (r.day_number, r.position_in_day, r.visit_minutes)
            for r in db.scalars(items)
        ] == [(1, 1, 90)]
    call("DELETE", path, owner, expected=204)
    call("GET", path, owner, expected=404)
    assert call("GET", "/itineraries", owner)["items"] == []
    with Session(engine) as db:
        assert db.scalars(items).all() == []
