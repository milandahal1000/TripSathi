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

from app.core.security import hash_password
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
    call("GET", "/admin/dashboard", expected=401)
    call("GET", "/admin/dashboard", other, expected=403)
    admin_id = call("GET", "/auth/me", other)["id"]
    with Session(engine) as db:
        db.get(User, admin_id).role = "admin"
        db.commit()
    summary = call("GET", "/admin/dashboard", other)
    assert summary["registered_users"] >= 2
    assert summary["saved_trips"] == 1
    assert summary["most_saved"] == [{"name": "Rara Lake", "count": 1}]
    assert summary["rating_count"] == 2
    assert summary["average_rating"] == 2.5
    assert (
        sum(p["count"] for p in summary["provinces"]) == summary["active_destinations"]
    )
    page = call("GET", "/admin/destinations?q=rArA%20lake&page_size=1", other)
    assert page["items"][0]["id"] == "D048"
    assert call("GET", "/admin/destinations?q=%25", other)["total"] == 0
    call("DELETE", path, owner, expected=204)
    assert call("GET", "/admin/dashboard", other)["most_saved"] == []
    call("GET", path, owner, expected=404)
    assert call("GET", "/itineraries", owner)["items"] == []
    with Session(engine) as db:
        assert db.scalars(items).all() == []


def test_settings_are_private_and_password_change_revokes_sessions():
    engine = create_engine(os.environ["DATABASE_URL"])
    email = f"profile-{uuid4().hex}@example.test"
    password = f"Trail!5{uuid4().hex}"
    account = User(
        display_name="Traveler", email=email, password_hash=hash_password(password)
    )
    with Session(engine) as db:
        db.add(account)
        db.commit()
        user_id = account.id

    def login(identifier, secret):
        return call(
            "POST", "/auth/login", body={"identifier": identifier, "password": secret}
        )["access_token"]

    try:
        token = login(email, password)
        details = {
            "display_name": "  Traveler One ",
            "email": email.upper(),
            "phone_number": "+9779812345678",
        }
        call("PUT", "/auth/me", token, details, expected=403)
        details["current_password"] = password
        updated = call("PUT", "/auth/me", token, details)
        assert updated["display_name"] == "Traveler One" and updated["email"] == email
        assert updated["has_password"] and not updated["google_linked"]
        assert "password_hash" not in updated and "google_subject" not in updated
        preferences = {
            "budget_min_npr": 0,
            "budget_max_npr": 25000,
            "trip_days": 4,
            "interests": ["Nature", "nature"],
        }
        path = "/auth/me/preferences"
        call("PUT", path, token, {"travel_preferences": preferences})
        profile = call("GET", "/auth/me", token)["travel_preferences"]
        assert profile["interests"] == ["nature", "nature"]
        assert profile["travel_month"] is None
        assert (
            call("PUT", path, token, {"travel_preferences": None})["travel_preferences"]
            is None
        )
        change = {"current_password": password, "password": "short"}
        response = call("PUT", "/auth/me/password", token, change, expected=422)
        assert password not in str(response) and "short" not in str(response)
        change["password"] = f"Pass#6{uuid4().hex}"
        call("PUT", "/auth/me/password", token, change, expected=204)
        call("GET", "/auth/me", token, expected=401)
        fresh = login(details["phone_number"], change["password"])
        assert call("GET", "/auth/me", fresh)["id"] == user_id
    finally:
        with engine.begin() as db:
            db.execute(delete(User).where(User.id == user_id))
        engine.dispose()


def test_explore_planning_filter_counts_and_detail_use_the_same_sourced_months():
    page = call("GET", "/destinations?planning_only=true&page_size=2")
    assert len(page["items"]) == 2
    assert page["total"] == 12 and page["total_pages"] == 6
    assert all(item["planning_months"] for item in page["items"])
    result = call("GET", "/destinations?q=Rara%20Lake&planning_only=true")
    lake = call("GET", "/destinations/D048")
    assert result["items"] == [lake]
    assert lake["planning_months"] == [4, 5, 9, 10, 11]
    assert call("GET", "/destinations/D001")["planning_months"] == []
    assert call("GET", "/destinations?q=Ilam%20Tea&planning_only=true")["total"] == 0
