"""Check the panel with the real DB grants. Roll all test writes back."""

from contextlib import contextmanager
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, text

import auth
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
        try:
            yield connection
        finally:
            transaction.rollback()


def register(client):
    login = {"email": f"{uuid4()}@example.com", "password": "Aa1!" + uuid4().hex}
    result = client.post("/api/auth/register", json={"name": "Example", **login})
    assert result.status_code == 201 and not result.json()["is_admin"]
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
    assert client.post("/api/auth/login", json=login).is_success
    assert client.get(ROOT + "/catalog").is_success
    assert set_role(db, login["email"], False)
    assert client.get(ROOT + "/catalog").status_code == 401
    assert not client.post("/api/auth/login", json=login).json()["is_admin"]


def test_catalog_updates_and_stale_writes(admin, db):
    response = admin.get(ROOT + "/catalog")
    assert response.headers["cache-control"] == "no-store"
    catalog = response.json()
    place = catalog["destinations"][0]
    path = ROOT + "/destinations/" + place["id"]
    edit = {
        k: place[k]
        for k in (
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
        {"name": "Other"},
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
