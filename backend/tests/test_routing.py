import json
from unittest.mock import Mock

import pytest
from pydantic import SecretStr

from app.services.routing import openrouteservice as ors

POINTS = ((85.3, 27.7), (85.4, 27.8))


@pytest.fixture
def provider(monkeypatch):
    factory = Mock()
    monkeypatch.setattr(ors, "HTTPSConnection", factory)
    response = factory.return_value.getresponse.return_value
    response.status = 200
    return ors.OpenRouteService(SecretStr("fixture-key")), factory, response


def test_matrix_preserves_order_direction_and_unreachable_legs(provider, monkeypatch):
    service, factory, response = provider
    monkeypatch.setattr(ors, "monotonic", lambda: 10)
    response.read.return_value = (
        b'{"durations":[[0,60.01],[null,0]],"distances":[[0,123.4],[null,0]]}'
    )
    result = service.matrix(POINTS)
    assert result == ((ors.Leg(0, 0), ors.Leg(2, 124)), (None, ors.Leg(0, 0)))
    method, path = factory.return_value.request.call_args.args
    sent = factory.return_value.request.call_args.kwargs
    assert (method, path) == ("POST", "/openrouteservice/v2/matrix/driving-car")
    assert json.loads(sent["body"]) == {
        "locations": [[85.3, 27.7], [85.4, 27.8]],
        "metrics": ["duration", "distance"],
        "units": "m",
    }
    assert sent["headers"]["Authorization"] == "fixture-key"
    factory.assert_called_once_with("api.heigit.org", timeout=8)
    assert service.matrix(POINTS) == result
    assert response.read.call_count == 1
    monkeypatch.setattr(ors, "monotonic", lambda: 910)
    service.matrix(POINTS)
    assert response.read.call_count == 2


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"durations": [[0]], "distances": [[0]]},
        {"durations": [[0, -1], [0, 0]], "distances": [[0, 1], [0, 0]]},
        {"durations": [[0, True], [0, 0]], "distances": [[0, 1], [0, 0]]},
        {"durations": [[0, 1], [0, 0]], "distances": [[0, float("inf")], [0, 0]]},
    ],
)
def test_invalid_matrix_never_becomes_zero_travel(provider, payload):
    service, _, response = provider
    response.read.return_value = json.dumps(payload).encode()
    with pytest.raises(ors.RoutingUnavailable, match="invalid matrix"):
        service.matrix(POINTS)


def test_geojson_route_uses_provider_line_and_rejects_malformed_geometry(provider):
    service, factory, response = provider
    line = [POINTS[0], (85.35, 27.75), POINTS[1]]
    response.read.return_value = json.dumps(
        {
            "features": [{"geometry": {"type": "LineString", "coordinates": line}}],
        }
    ).encode()
    assert service.geometry(POINTS) == tuple(line)
    args = factory.return_value.request.call_args
    assert args.args[1] == "/openrouteservice/v2/directions/driving-car/geojson"
    assert json.loads(args.kwargs["body"])["coordinates"] == [list(p) for p in POINTS]
    response.read.return_value = json.dumps(
        {
            "features": [
                {"geometry": {"type": "LineString", "coordinates": [[999, 0], [0, 0]]}}
            ]
        }
    ).encode()
    with pytest.raises(ors.RoutingUnavailable, match="invalid map route"):
        service.geometry(POINTS[::-1])


@pytest.mark.parametrize(
    ("status", "message"),
    [(403, "could not supply"), (429, "limit"), (503, "could not supply")],
)
def test_failed_requests_are_closed_and_can_be_retried(provider, status, message):
    service, factory, response = provider
    response.status = status
    for _ in range(2):
        with pytest.raises(ors.RoutingUnavailable, match=message):
            service.matrix(POINTS)
    assert factory.return_value.close.call_count == 2


def test_no_key_or_provider_timeout(provider):
    service, factory, _ = provider
    with pytest.raises(ors.RoutingUnavailable, match="not configured"):
        ors.OpenRouteService(None).matrix(POINTS)
    factory.assert_not_called()
    factory.return_value.getresponse.side_effect = TimeoutError()
    with pytest.raises(ors.RoutingUnavailable, match="unavailable"):
        service.geometry(POINTS)
    factory.return_value.close.assert_called_once()


def test_local_nepal_routing_uses_private_matrix_and_geojson_without_key(monkeypatch):
    factory = Mock()
    monkeypatch.setattr(ors, "HTTPConnection", factory)
    response = factory.return_value.getresponse.return_value
    response.status = 200
    line = [POINTS[0], (85.36, 27.71), POINTS[1]]
    response.read.side_effect = [
        b'{"durations":[[0,60],[72,0]],"distances":[[0,500],[620,0]]}',
        json.dumps(
            {"features": [{"geometry": {"type": "LineString", "coordinates": line}}]}
        ).encode(),
    ]
    service = ors.OpenRouteService(SecretStr("hosted-only"), local=True)
    assert service.matrix(POINTS)[0][1] == ors.Leg(1, 500)
    assert service.geometry(POINTS) == tuple(line)
    factory.assert_called_with("routing", 8082, timeout=8)
    calls = factory.return_value.request.call_args_list
    assert [call.args[1] for call in calls] == [
        "/ors/v2/matrix/driving-car",
        "/ors/v2/directions/driving-car/geojson",
    ]
    assert all("Authorization" not in call.kwargs["headers"] for call in calls)
