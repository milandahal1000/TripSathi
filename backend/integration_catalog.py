"""Run with pytest against a migrated, seeded local PostgreSQL database."""

import json

from fastapi.testclient import TestClient
from sqlalchemy import func, select, text

from catalog import destinations, metadata, prices, published_destinations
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
        # Simulate an existing installation before the supplemental transfer seed.
        original = {
            name: [
                row
                for row in items
                if row.get("transport_id", row.get("id"))
                not in {f"T{i}" for i in range(30, 38)}
            ]
            for name, items in rows.items()
        }
        seed(connection, original)

        def plannable():
            return {
                row.id
                for row in connection.execute(published_destinations())
                if row.planning_available
            }

        before = plannable()
        assert len(before) == 6
        seed(
            connection,
            {
                name: [
                    row
                    for row in items
                    if row.get("transport_id", row.get("id"))
                    not in {"T34", "T35", "T36", "T37"}
                ]
                for name, items in rows.items()
            },
        )
        assert plannable() == before | {"D04", "D06"}
        seed(connection, rows)
        assert plannable() == before | {"D04", "D06", "D09", "D10"}
        edit = destinations.update().where(destinations.c.id == "D01")
        connection.execute(
            edit.values(description="Local correction", status="archived")
        )
        transfer = prices.update().where(prices.c.id == "T30")
        connection.execute(transfer.values(notes="Local transfer notes"))
        seed(connection, rows)
        assert (
            connection.scalar(select(prices.c.notes).where(prices.c.id == "T30"))
            == "Local transfer notes"
        )
        assert (
            connection.scalar(
                select(destinations.c.status).where(destinations.c.id == "D01")
            )
            == "archived"
        )
        for table in metadata.sorted_tables:
            count = connection.scalar(select(func.count()).select_from(table))
            assert count == len(rows[table.name])
        assert (
            connection.scalar(
                select(destinations.c.description).where(destinations.c.id == "D01")
            )
            == "Local correction"
        )


def test_app_role_has_only_scoped_catalog_grants():
    with engine.connect() as connection:
        role = connection.execute(
            text(
                "SELECT current_user, rolsuper, rolcreatedb, rolcreaterole, "
                "has_schema_privilege('public', 'CREATE') FROM pg_roles WHERE rolname = current_user"
            )
        ).one()
        assert tuple(role) == ("tripsathi", False, False, False, False)
        for table in metadata.tables:
            grants = connection.execute(
                text(
                    "SELECT has_table_privilege(:table, 'SELECT'), "
                    "has_table_privilege(:table, 'INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER')"
                ),
                {"table": table},
            ).one()
            assert tuple(grants) == (True, False), table
            writable = set(
                connection.scalars(
                    text(
                        "SELECT column_name FROM information_schema.column_privileges "
                        "WHERE table_schema = current_schema() AND table_name = :table "
                        "AND grantee = current_user AND privilege_type = 'UPDATE'"
                    ),
                    {"table": table},
                )
            )
            expected = {
                "destinations": {
                    "name",
                    "district",
                    "hub",
                    "cover",
                    "status",
                    "description",
                    "tags",
                    "access",
                    "source_url",
                    "checked_on",
                },
                "simulated_rates": {"low", "high", "capacity", "confirmed_capacity"},
                "prices": {
                    "charge_unit",
                    "low",
                    "high",
                    "notes",
                    "evidence",
                    "source_url",
                    "checked_on",
                },
            }
            assert writable == expected.get(table, set())
            insertable = set(
                connection.scalars(
                    text(
                        "SELECT column_name FROM information_schema.column_privileges "
                        "WHERE table_schema = current_schema() AND table_name = :table "
                        "AND grantee = current_user AND privilege_type = 'INSERT'"
                    ),
                    {"table": table},
                )
            )
            assert insertable == (
                expected["destinations"] if table == "destinations" else set()
            )
        assert not connection.scalar(
            text(
                "SELECT has_table_privilege('administrators', 'INSERT,UPDATE,DELETE,TRUNCATE')"
            )
        )


def test_live_catalog():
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
        assert data["planning_available"] and data["planning_note"] is None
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
    for ref, name in [
        ("D01", "Charikot"),
        ("D02", "Chitwan · Sauraha"),
        ("D09", "Ghandruk"),
        ("D10", "Langtang Valley"),
    ]:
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
        ("D04", "incomplete"),
        ("D06", "incomplete"),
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


def test_apply_server_revision():
    client = TestClient(app)
    endpoint = "/api/itineraries"
    trip = {
        "origin": "Kathmandu",
        "destination_id": "D01",
        "days": 3,
        "party_size": 4,
        "budget_npr": 50000,
        "interests": ["hiking"],
        "preferences": "private text",
    }
    current = client.post(endpoint, json=trip).json()["plan"]
    stop = next(s for s in current["nearby"] if s["id"] == "N02")
    for choice in stop["choices"]:
        response = client.post(
            endpoint, json={**trip, "days": choice["days"], "stops": [choice["edit"]]}
        )
        assert response.status_code == 200
        assert "private text" not in response.text
        assert response.json()["plan"]["summary"] == choice["summary"]
        added = next(p for p in response.json()["plan"]["nearby"] if p["id"] == "N02")
        assert added["without"] == {
            "days": trip["days"],
            "stops": [],
            "summary": current["summary"],
        }
    change = {"place_id": "N02", "action": "replace", "ticket_id": "A01"}
    for edit in [
        {"stops": [{**change, "price": 0}]},
        {"stops": [{**change, "place_id": "N08"}]},
        {"stops": [{**change, "ticket_id": "A33"}]},
        {"stops": [change, change]},
        {"stops": [{**change, "action": "fit"}]},
        {"stops": [{**change, "action": "extend"}], "days": 2},
        {"early_buses": True},
        {"destination_id": "D02", "early_buses": True, "outbound": "private_car"},
    ]:
        response = client.post(endpoint, json={**trip, **edit})
        assert response.status_code == 422
        assert "private text" not in response.text


def test_live_budget_fallback():
    client = TestClient(app)
    trip = {
        "origin": "Kathmandu",
        "destination_id": "D02",
        "days": 3,
        "party_size": 4,
        "budget_npr": 60000,
        "interests": ["wildlife"],
    }

    def itinerary(**kwargs):
        response = client.post("/api/itineraries", json={**trip, **kwargs})
        assert response.status_code == 200
        return response.json()["plan"]

    car = itinerary(outbound="private_car")
    offer = car["budget_help"]
    assert (car["summary"]["low"], car["summary"]["high"]) == (62063, 73663)
    assert offer["alternatives"] == []
    early = itinerary(early_buses=True)
    assert early["budget_help"] is None
    assert offer["cheaper"]["summary"] == early["summary"]
    assert early["summary"]["high"] == 56536
    fallback = itinerary(days=2, budget_npr=30000)["budget_help"]
    assert fallback["cheaper"]["summary"]["shortfall"] == 7736
    (other,) = fallback["alternatives"]
    assert other["id"] == "D01"
    assert (
        other["summary"]
        == itinerary(destination_id=other["id"], days=2, budget_npr=30000)["summary"]
    )
    assert not itinerary(days=2, budget_npr=10000)["budget_help"]["alternatives"]
