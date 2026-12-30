"""Check the panel with the real DB grants. Roll all test writes back."""

from base64 import b64encode
from contextlib import contextmanager
from io import BytesIO
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import select, text

import auth
import main
from accounts import administrators
from catalog import destination_details
from database import database_engine
from main import app
from manage_admin import set_role
from recommendations import catalog_profiles, destination_text

ROOT = "/api/auth/admin"
HEADER = {"X-TripSathi": "1"}


@pytest.fixture
def db(monkeypatch):
    auth.attempts.cache_clear()
    with database_engine(admin=True).connect() as connection:
        transaction = connection.begin()

        @contextmanager
        def begin():
            with connection.begin_nested():
                connection.execute(text("SET LOCAL ROLE tripsathi"))
                yield connection
                connection.execute(text("RESET ROLE"))

        monkeypatch.setattr(app.state, "engine", SimpleNamespace(begin=begin))
        monkeypatch.setattr(main, "engine", SimpleNamespace(connect=begin))
        monkeypatch.setattr(app.state, "model", None, raising=False)
        try:
            yield connection
        finally:
            transaction.rollback()


def register(client):
    login = {"email": f"{uuid4()}@example.com", "password": "Aa1!" + uuid4().hex}
    result = client.post("/api/auth/register", json={"name": "Example", **login})
    assert result.status_code == 201 and not result.json()["is_admin"]
    assert result.json()["role"] == "traveler"
    return login


@pytest.fixture
def admin(db):
    client = TestClient(app, headers=HEADER)
    login = register(client)
    assert set_role(db, login["email"], True)
    assert client.get("/api/auth/session").json()["user"] is None
    assert client.post("/api/auth/login", json=login).json()["is_admin"]
    return client


def test_admin_access_denied_and_revoked(db):
    client = TestClient(app, headers=HEADER)
    assert client.get("/api/auth/session").json()["role"] == "guest"
    for expected in [401, 403]:
        assert client.get(ROOT + "/catalog").status_code == expected
        assert client.post(ROOT + "/users", json={}).status_code == expected
        assert (
            client.post(ROOT + "/users/" + str(uuid4()) + "/sign-out").status_code
            == expected
        )
        if expected == 401:
            login = register(client)
    assert (
        client.post(
            "/api/auth/profile",
            json={"name": "Test", "email": login["email"], "is_admin": True},
        ).status_code
        == 422
    )
    assert set_role(db, login["email"], True)
    assert not set_role(db, login["email"], True)
    assert client.post("/api/auth/login", json=login).json()["role"] == "admin"
    assert client.get("/api/auth/session").json()["role"] == "admin"
    assert client.get(ROOT + "/catalog").is_success
    assert set_role(db, login["email"], False)
    assert client.get(ROOT + "/catalog").status_code == 401
    assert client.get("/api/auth/session").json()["role"] == "guest"
    assert not client.post("/api/auth/login", json=login).json()["is_admin"]
    assert client.get("/api/auth/session").json()["role"] == "traveler"


def test_all_admin_routes_require_membership(db):
    client = TestClient(app, headers=HEADER)
    routes = [
        (method, path)
        for path, methods in app.openapi()["paths"].items()
        if path.startswith(ROOT + "/")
        for method in methods
    ]
    assert routes
    for status in (401, 403):
        # Authorization must run before input validation or resource lookup.
        for method, path in routes:
            assert client.request(method, path, json={}).status_code == status, path
        if status == 401:
            login = register(client)
    payload = {"name": "Test", "email": login["email"], "role": "admin"}
    assert client.post("/api/auth/profile", json=payload).status_code == 422
    assert client.get("/api/auth/session").json()["role"] == "traveler"


def test_catalog_updates_and_stale_writes(admin, db):
    response = admin.get(ROOT + "/catalog")
    assert response.headers["cache-control"] == "no-store"
    catalog = response.json()
    place = catalog["destinations"][0]
    path = ROOT + "/destinations/" + place["id"]
    edit = {
        k: place[k]
        for k in (
            "name",
            "district",
            "hub",
            "description",
            "access",
            "tags",
            "source_url",
            "checked_on",
            "version",
        )
    }
    edit.update(description="Updated mountain walk", tags=["culture", "hiking"])
    for invalid in (
        {"tags": []},
        {"tags": ["culture", "culture"]},
        {"source_url": "https://name@example.com/"},
        {"name": "   "},
        {"district": ""},
        {"hub": ""},
        {"id": "D987"},
        {"checked_on": "2999-01-01"},
    ):
        assert admin.post(path, json={**edit, **invalid}).status_code == 422
    assert admin.post(path, json=edit, headers={"X-TripSathi": ""}).status_code == 403
    assert (
        admin.post(
            path, json=edit, headers={"Origin": "https://other.example"}
        ).status_code
        == 403
    )
    traveler = TestClient(app, headers=HEADER)
    register(traveler)
    assert traveler.post(path, json=edit).status_code == 403
    assert place["hub_locked"]
    assert admin.post(path, json={**edit, "hub": "Other"}).status_code == 409
    assert admin.post(path, json=edit).is_success
    assert admin.post(path, json=edit).status_code == 409
    assert destination_details(db, place["id"])["description"] == edit["description"]
    assert edit["description"] in destination_text(catalog_profiles(db)[place["id"]])

    item = next(p for p in catalog["prices"] if p["id"] == "T01")
    price = {
        k: item[k]
        for k in (
            "low",
            "high",
            "notes",
            "evidence",
            "source_url",
            "checked_on",
            "version",
        )
    }
    url = ROOT + "/prices/T01"
    assert traveler.post(url, json=price).status_code == 403
    for invalid in (
        {"high": -1},
        {"low": True},
        {"low": 100, "high": 50},
        {"evidence": "Quote needed"},
        {"low": None, "high": None},
        {"currency": "USD"},
        {"charge_unit": "other"},
    ):
        assert admin.post(url, json={**price, **invalid}).status_code == 422
    assert admin.post(url, json={**price, "low": 1200, "high": 1200}).is_success
    assert admin.post(url, json=price).status_code == 409
    assert destination_details(db, "D01")["transport"][0]["low"] == 1200


def test_replace_simulation_and_preserve_saved_costs(admin):
    trip = {
        "origin": "Kathmandu",
        "days": 1,
        "party_size": 5,
        "budget_npr": 90000,
        "interests": ["nature"],
        "destination_id": "D06",
    }
    original = admin.post("/api/itineraries", json=trip).json()
    saved = "/api/auth/trips/" + original["version"]
    assert admin.post(saved, json=trip).is_success
    assert original["plan"]["summary"]["simulated"]
    assert original["plan"]["summary"]["catalog_subtotal"]["low"] is None

    def rate(ref):
        row = next(
            row
            for row in admin.get(ROOT + "/catalog").json()["prices"]
            if row["id"] == ref
        )
        return {
            k: row[k]
            for k in (
                "version",
                "notes",
                "source_url",
                "checked_on",
                "low",
                "high",
                "evidence",
                "assumption",
            )
        }

    # Admin edits to a fallback cannot silently turn it into a quote.
    row = rate("T32")
    url = ROOT + "/prices/T32"
    row["assumption"]["capacity"] = 0
    assert admin.post(url, json=row).status_code == 422
    row["assumption"]["capacity"] = 5
    assert admin.post(url, json=row).is_success
    assert admin.post(url, json=row).status_code == 409
    updated = admin.post("/api/itineraries", json=trip).json()["plan"]["summary"]
    assert updated["low"] == original["plan"]["summary"]["low"] - 3500
    assert updated["simulated"] and updated["status"] == "incomplete"
    for ref in ("T32", "T33", "A29", "M06"):
        row = rate(ref)
        row.update(
            low=100,
            high=100,
            evidence="Operator tariff",
            source_url="https://example.org/rate",
        )
        if ref.startswith("T"):
            row["assumption"]["confirmed_capacity"] = 3
        assert admin.post(ROOT + "/prices/" + ref, json=row).is_success
    current = admin.post("/api/itineraries", json=trip).json()["plan"]["summary"]
    assert current["status"] == "within" and current["high"] == 1400
    assert not current.get("simulated")
    assert admin.get(saved).json()["plan"]["summary"] == original["plan"]["summary"]
    assert admin.post(saved, json=trip).status_code == 409


def test_users_are_scoped_and_session_revocation_excludes_admins(admin, db):
    traveler = TestClient(app, headers=HEADER)
    login = register(traveler)
    response = admin.post(ROOT + "/users", json={"query": login["email"]})
    assert response.json()["total"] == 1
    row = response.json()["users"][0]
    assert set(row) == {
        "id",
        "name",
        "email",
        "is_admin",
        "active_sessions",
        "created_at",
    }
    assert row["active_sessions"] == 1
    assert admin.post(ROOT + "/users/" + row["id"] + "/sign-out").is_success
    assert traveler.get("/api/auth/session").json()["user"] is None
    assert traveler.post("/api/auth/login", json=login).is_success
    admin_id = db.scalar(select(administrators.c.account_id))
    assert admin.post(ROOT + f"/users/{admin_id}/sign-out").status_code == 403
    assert admin.get(ROOT + "/catalog").is_success


NEW_PLACE = {
    "name": "Test valley",
    "district": "Sample",
    "hub": "Town",
    "tags": ["nature"],
    "description": "A valley walk.",
    "access": "Follow the trail.",
    "source_url": "https://example.org/trail",
    "checked_on": "2025-01-01",
}
TRIP = {
    "origin": "Kathmandu",
    "days": 2,
    "party_size": 4,
    "budget_npr": 30000,
    "interests": ["wildlife"],
}


def place_row(admin, ref):
    rows = admin.get(ROOT + "/catalog").json()["destinations"]
    return next(row for row in rows if row["id"] == ref)


def test_destination_authorization_and_validation(db, admin):
    client = TestClient(app, headers=HEADER)
    url = ROOT + "/destinations"
    for status in [401, 403]:
        assert client.post(url, json=NEW_PLACE).status_code == status
        assert client.get(url + "/D01/cover").status_code == status
        for action in ["publish", "archive", "restore"]:
            assert (
                client.post(url + "/D01/" + action, json={"version": "1"}).status_code
                == status
            )
        if status == 401:
            register(client)
    assert (
        admin.post(url, json=NEW_PLACE, headers={"X-TripSathi": ""}).status_code == 403
    )
    for invalid in [
        {"tags": []},
        {"status": "published"},
        {"id": "D12"},
        {"hub": " "},
        {"cover": "invalid!"},
        {"cover": b64encode(b"<svg/>").decode()},
        {"cover": "A" * 7_000_000},
        {"source_url": "javascript:alert(1)"},
    ]:
        assert admin.post(url, json={**NEW_PLACE, **invalid}).status_code == 422
    assert admin.post(url, json={**NEW_PLACE, "name": "  cHaRIKOT "}).status_code == 409


def test_destination_lifecycle_and_private_cover(admin):
    image = BytesIO()
    exif = Image.Exif()
    exif[270] = "Private photo description"
    Image.new("RGB", (2000, 400)).save(image, "PNG", exif=exif)
    url = ROOT + "/destinations"
    create = admin.post(
        url, json={**NEW_PLACE, "cover": b64encode(image.getvalue()).decode()}
    )
    assert create.status_code == 201
    ref = create.json()["saved"]
    path = url + "/" + ref
    public = "/api/destinations/" + ref
    draft = place_row(admin, ref)
    assert draft["status"] == "draft" and draft["has_cover"]
    assert not draft["hub_locked"] and not draft["planning_available"]
    assert "cover" not in draft
    assert (
        admin.get(public).status_code == admin.get(public + "/cover").status_code == 404
    )
    assert admin.get(path + "/cover").headers["content-type"] == "image/jpeg"
    assert ref not in {p["id"] for p in admin.get("/api/destinations").json()}
    edit = {
        **NEW_PLACE,
        "name": "Renamed",
        "hub": "Village",
        "version": draft["version"],
    }
    assert admin.post(path, json=edit).is_success
    assert (
        admin.post(path + "/publish", json={"version": draft["version"]}).status_code
        == 409
    )

    def transition(action, expected):
        version = place_row(admin, ref)["version"]
        assert admin.post(path + "/" + action, json={"version": version}).is_success
        assert place_row(admin, ref)["status"] == expected

    transition("publish", "published")
    listing = admin.get(public).json()
    assert listing["name"] == "Renamed" and listing["hub"] == "Village"
    assert listing["has_cover"] and listing["transport"] == []
    assert {"status", "cover", "version", "hub_locked"}.isdisjoint(listing)
    cover = admin.get(public + "/cover")
    assert cover.headers["cache-control"] == "no-store"
    processed = Image.open(BytesIO(cover.content))
    assert processed.size == (1600, 320)
    assert processed.format == "JPEG" and not processed.getexif()
    assert (
        admin.post("/api/itineraries", json={**TRIP, "destination_id": ref}).status_code
        == 422
    )
    transition("archive", "archived")
    assert (
        admin.get(public).status_code == admin.get(public + "/cover").status_code == 404
    )
    archived = place_row(admin, ref)
    version = {"version": archived["version"]}
    assert admin.post(path + "/publish", json=version).status_code == 409
    assert admin.post(path, json={**edit, **version}).status_code == 409
    transition("restore", "draft")
    assert admin.get(public).status_code == 404
    assert admin.post(
        path,
        json={
            **edit,
            "version": place_row(admin, ref)["version"],
            "cover": None,
            "publish": True,
        },
    ).is_success
    assert not admin.get(public).json()["has_cover"]


def test_archive_excludes_linked_destination_from_all_trip_paths(admin, db):
    path = ROOT + "/destinations/D01"
    version = place_row(admin, "D01")["version"]
    assert admin.post(path + "/archive", json={"version": version}).is_success
    assert "D01" not in catalog_profiles(db)
    assert (
        admin.post(
            ROOT + "/destinations", json={**NEW_PLACE, "name": "Charikot"}
        ).status_code
        == 409
    )
    for endpoint in ["trip-requests/validate", "itineraries"]:
        assert (
            admin.post(
                "/api/" + endpoint, json={**TRIP, "destination_id": "D01"}
            ).status_code
            == 404
        )
    result = admin.post("/api/recommendations", json=TRIP).json()
    assert "D01" not in result["available_ids"]
    assert "D01" not in result["estimates"]
    assert all(m["id"] != "D01" for m in result["rankings"]["baseline"])
    plan = admin.post(
        "/api/itineraries", json={**TRIP, "destination_id": "D02"}
    ).json()["plan"]
    assert plan["budget_help"]["alternatives"] == []
    for action in ["restore", "publish"]:
        version = place_row(admin, "D01")["version"]
        assert admin.post(path + "/" + action, json={"version": version}).is_success
    restored = admin.get("/api/destinations/D01").json()
    assert (
        restored["planning_available"]
        and restored["nearby_places"]
        and restored["transport"]
    )


def test_create_and_edit_published_listing(admin):
    url = ROOT + "/destinations"
    response = admin.post(url, json={**NEW_PLACE, "publish": True})
    assert response.status_code == 201
    ref = response.json()["saved"]
    assert int(ref[1:]) > 10
    public = "/api/destinations/" + ref
    listing = admin.get(public).json()
    assert listing["name"] == NEW_PLACE["name"] and not listing["planning_available"]
    assert ref in {p["id"] for p in admin.get("/api/destinations").json()}
    assert (
        ref not in admin.post("/api/recommendations", json=TRIP).json()["available_ids"]
    )
    version = place_row(admin, ref)["version"]
    edit = {**NEW_PLACE, "version": version, "district": "New district"}
    assert admin.post(url + "/" + ref, json=edit).is_success
    assert admin.get(public).json()["district"] == "New district"
    assert (
        admin.post(url + "/" + ref + "/archive", json={"version": version}).status_code
        == 409
    )
    assert admin.get(public).is_success
