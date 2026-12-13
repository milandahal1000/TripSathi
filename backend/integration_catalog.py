"""Run with pytest against a migrated, seeded local PostgreSQL database."""

import json

from fastapi.testclient import TestClient
from sqlalchemy import func, select, text

from catalog import destinations, metadata
from database import database_engine
from main import app, engine
from seed import catalog_rows, seed
from workbook import SNAPSHOT


def test_seed_twice_preserves_local_edits():
    rows = catalog_rows(json.loads(SNAPSHOT.read_text()))
    with database_engine(admin=True).connect() as connection:
        # All writes are isolated in a schema rolled back when this connection closes.
        connection.execute(text("CREATE SCHEMA seed_test"))
        connection.execute(text("SET LOCAL search_path TO seed_test"))
        metadata.create_all(connection)
        seed(connection, rows)
        edit = destinations.update().where(destinations.c.id == "D01")
        connection.execute(edit.values(description="Local correction"))
        seed(connection, rows)
        for table in metadata.sorted_tables:
            count = connection.scalar(select(func.count()).select_from(table))
            assert count == len(rows[table.name])
        assert (
            connection.scalar(
                select(destinations.c.description).where(destinations.c.id == "D01")
            )
            == "Local correction"
        )


def test_live_catalog():
    with engine.connect() as connection:
        assert not connection.scalar(
            text("SELECT has_table_privilege('prices', 'UPDATE')")
        )
    client = TestClient(app)
    response = client.get("/api/destinations")
    assert response.status_code == 200
    assert len(response.json()) == 10
    assert client.get("/api/destinations/D99").status_code == 404
    for profile in response.json():
        ref = profile["id"]
        response = client.get(f"/api/destinations/{ref}")
        assert response.status_code == 200
        data = response.json()
        assert data["source_url"] == profile["source_url"]
        options = data["activities"] + data["transport"] + data["stays_and_meals"]
        assert all(
            item["destination_id"] == ref and item["source_url"] for item in options
        )
        ids = {item["id"] for item in options}
        assert all(set(p["related_ids"]) <= ids for p in data["nearby_places"])
        if ref == "D01":
            assert data["nearby_places"][1]["related_ids"] == [
                "A01",
                "A02",
                "A03",
                "A04",
                "T05",
            ]
            assert data["transport"][4]["low"] is None
        if ref == "D02":
            assert data["transport"][0]["legs"][0]["departure"] == "07:30:00"
            assert data["activities"][8]["max_group"] == 8


def test_trip_requests_against_seeded_routes():
    client = TestClient(app)
    endpoint = "/api/trip-requests/validate"
    trip = {
        "origin": "Kathmandu",
        "days": 3,
        "party_size": 4,
        "budget_npr": 60000,
        "interests": ["nature", "wildlife"],
        "preferences": "private text",
    }
    response = client.post(endpoint, json=trip)
    assert response.status_code == 200
    assert len(response.json()["available_ids"]) == 10
    assert "private text" not in response.text
    for ref, name in [("D01", "Charikot"), ("D02", "Chitwan · Sauraha")]:
        response = client.post(endpoint, json={**trip, "destination_id": ref})
        assert response.status_code == 200
        assert response.json()["destination"] == name
        assert response.json()["budget_npr"] == 60000
        assert response.json()["warning"] is None
    solo = client.post(
        endpoint, json={**trip, "days": 1, "party_size": 1, "destination_id": "D07"}
    )
    assert solo.status_code == 200
    assert "return" in solo.json()["warning"]
    assert client.post(endpoint, json={**trip, "origin": "Delhi"}).status_code == 422
    assert (
        client.post(endpoint, json={**trip, "destination_id": "D99"}).status_code == 404
    )


def test_live_itineraries():
    client = TestClient(app)
    trip = {
        "origin": "Kathmandu",
        "days": 3,
        "party_size": 4,
        "budget_npr": 60000,
        "interests": ["nature", "wildlife"],
        "preferences": "private note",
    }
    for ref, status in [
        ("D01", "incomplete"),
        ("D02", "within"),
        ("D10", "unavailable"),
    ]:
        response = client.post("/api/itineraries", json={**trip, "destination_id": ref})
        assert response.status_code == 200
        assert response.json()["plan"]["summary"]["status"] == status
        assert "private note" not in response.text
    assert (
        client.post(
            "/api/itineraries", json={**trip, "destination_id": "D99"}
        ).status_code
        == 404
    )
