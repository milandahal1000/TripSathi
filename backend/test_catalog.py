import json
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from main import app, engine
from seed import catalog_rows
from workbook import SNAPSHOT


def test_snapshot():
    rows = catalog_rows(json.loads(SNAPSHOT.read_text()))
    assert {key: len(items) for key, items in rows.items()} == {
        "destinations": 10,
        "activities": 52,
        "nearby_places": 24,
        "nearby_links": 33,
        "transport": 37,
        "route_legs": 43,
        "stays_and_meals": 38,
        "prices": 127,
        "simulated_rates": 20,
    }
    prices = {p["id"]: p for p in rows["prices"]}
    assert sum(p["low"] is None for p in prices.values()) == 57
    assert prices["T05"]["low"] is None
    assert prices["A10"]["low"] == 0
    assert prices["H05"]["high"] is None
    assert prices["A02"]["visitor_category"] == "Indian citizen"
    assert prices["T02"]["evidence"] == "Planning estimate"
    assert prices["T01"]["evidence"] == "Official fare"
    legs = {(leg["transport_id"], leg["position"]): leg for leg in rows["route_legs"]}
    assert legs["T05", 2]["endpoint"] == "Charikot"
    assert legs["T12", 1]["min_minutes"] == 20
    assert legs["T12", 2]["min_minutes"] is None
    for ref, minutes in [("T30", 360), ("T31", 360), ("T32", 150), ("T33", 120)]:
        assert legs[ref, 1]["max_minutes"] == minutes
        assert legs[ref, 1]["departure"] is None
        assert prices[ref]["low"] is prices[ref]["high"] is None
        assert prices[ref]["checked_on"].isoformat() == "2026-12-30"


@pytest.mark.parametrize(
    ("sheet", "column", "value", "error"),
    [
        ("Activities", 0, "A02", "Duplicate ID"),
        ("Transport", 1, "Unknown", "unknown base"),
        ("Nearby Places", 7, "A99", "missing"),
        ("Nearby Places", 7, "A10", "cross-destination"),
        ("Nearby Places", 7, "A02–A01", "Reversed"),
        ("Nearby Places", 7, "A01, A01–A03", "duplicate links"),
        ("Transport", 4, None, "inconsistent prices"),
        ("Transport", 5, 100, "inconsistent prices"),
        ("Activities", 5, -1, "invalid Low"),
        ("Destinations", 7, "javascript:alert(1)", "invalid source URL"),
        ("Destinations", 7, "https://invalid host.test", "invalid source URL"),
        ("Destinations", 7, "https://example.org:abc/", "invalid source URL"),
        ("Destinations", 7, "https://user@example.org/", "invalid source URL"),
        ("Destinations", 7, "//example.org/", "invalid source URL"),
        ("Destinations", 7, "https://example.org:0/", "invalid source URL"),
        ("Destinations", 7, "https://example.org\\extra", "invalid source URL"),
        ("Destinations", 7, "https://example.org/\x1f", "invalid source URL"),
        ("Destinations", 7, "https://[", "invalid source URL"),
    ],
)
def test_invalid_input(sheet, column, value, error):
    data = json.loads(SNAPSHOT.read_text())
    data[sheet][0][column] = value
    with pytest.raises(ValueError, match=error):
        catalog_rows(data)


def test_bad_id_and_database_outage():
    client = TestClient(app)
    with patch.object(
        engine, "connect", side_effect=OperationalError(None, None, Exception("secret"))
    ):
        assert client.get("/api/destinations/invalid").status_code == 422
        for path in [
            "/api/destinations",
            "/api/destinations/D01",
            "/api/destinations/D100",
            "/api/destinations/D100/cover",
        ]:
            response = client.get(path)
            assert response.status_code == 503
            assert response.json() == {"detail": "Catalog unavailable"}
