from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from main import app, engine

client = TestClient(app)
endpoint = "/api/trip-requests/validate"
request_data = {
    "origin": "Kathmandu",
    "days": 3,
    "party_size": 4,
    "budget_npr": 60000,
    "interests": ["wildlife", "nature"],
    "preferences": "private preference",
}


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("days", 0),
        ("days", 31),
        ("days", 1.5),
        ("party_size", 0),
        ("party_size", 21),
        ("party_size", True),
        ("budget_npr", -1),
        ("budget_npr", 0),
        ("budget_npr", 10000001),
        ("budget_npr", "3000"),
        ("origin", " "),
        ("interests", []),
        ("interests", ["fishing"]),
        ("interests", ["food", "food"]),
        ("preferences", "private preference" * 30),
        ("preferences", " " * 300 + "x"),
        ("destination_id", "D01/invalid"),
        ("estimated_total", 100),
    ],
)
def test_rejects_invalid_requests_without_echoing_preferences(field, value):
    response = client.post(endpoint, json={**request_data, field: value})
    assert response.status_code == 422
    assert isinstance(response.json()["detail"], str)
    assert "private preference" not in response.text


def test_route_missing_and_outage():
    with patch.object(engine, "connect") as connect:
        db = connect.return_value.__enter__.return_value
        db.scalar.return_value = "Charikot"
        db.execute.return_value.all.return_value = [("D01", "Charikot", "Kathmandu")]
        response = client.post(endpoint, json={**request_data, "destination_id": "D01"})
        assert response.status_code == 422
        assert "outbound" in response.json()["detail"]
        connect.side_effect = OperationalError(None, None, Exception("internal"))
        response = client.post(endpoint, json=request_data)
        assert response.status_code == 503
        assert "internal" not in response.text


@pytest.mark.parametrize("path", [endpoint, "/api/recommendations", "/api/itineraries"])
def test_malformed_and_untrusted_fields_rejected_before_database(path, caplog):
    payload = {**request_data}
    if path == "/api/itineraries":
        payload["destination_id"] = "D02"
    with patch.object(engine, "connect") as connect:
        response = client.post(
            path,
            content=b'{"preferences":"private preference",',
            headers={"Content-Type": "application/json"},
        )
        assert response.status_code == 422 and "private preference" not in response.text
        for field in ("estimates", "total_npr", "start_time", "start_date", "plan"):
            response = client.post(path, json={**payload, field: "private preference"})
            assert response.status_code == 422
            assert "private preference" not in response.text
        connect.assert_not_called()
    assert "private preference" not in caplog.text


def test_no_cross_origin_read_access():
    response = client.options(
        "/api/itineraries",
        headers={
            "Origin": "https://other.example",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert "access-control-allow-origin" not in response.headers
    assert "access-control-allow-credentials" not in response.headers
