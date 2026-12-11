"""The generate endpoint revalidates selected records and uses provider geometry."""

from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import Mock

from app.api.v1.itineraries import generate_itinerary
from app.schemas.itineraries import ItineraryRequest
from app.services.recommendations.index import DestinationIndex
from app.services.routing.openrouteservice import Leg


def test_plan_uses_server_scores_and_reports_each_ineligible_or_incomplete_stop():
    keys = ["A", "B", "NO_MINUTES", "NO_POINT", "OFF_SEASON"]
    tags = {key: ["lake"] if key == "A" else ["park"] for key in keys}
    index = DestinationIndex.build(tags)
    request = SimpleNamespace(
        app=SimpleNamespace(state=SimpleNamespace(recommendation_index=index))
    )
    db = Mock()
    db.execute.return_value.mappings.return_value = [
        {
            "id": key,
            "name": key,
            "tags": tags[key],
            "daily_cost": Decimal(50),
            "suitability": "unknown" if key == "OFF_SEASON" else "suitable",
            "month_source": "fixture",
            "cost_assumption": None,
        }
        for key in keys
    ]
    db.scalars.return_value = [
        SimpleNamespace(
            id=key,
            name_en=key,
            longitude=None if key == "NO_POINT" else 85,
            latitude=28 if key == "B" else 27,
            visit_duration_minutes=None if key == "NO_MINUTES" else 30,
        )
        for key in keys
    ]
    profile = {
        "travel_month": 4,
        "trip_days": 2,
        "budget_min_npr": 0,
        "budget_max_npr": 100,
        "interests": ["lake"],
    }
    payload = ItineraryRequest.model_validate(
        {
            "profile": profile,
            "visits": [{"destination_id": key} for key in [*keys, "INACTIVE"]],
            "origin": [85, 27],
            "daily_limit_minutes": 40,
            "daily_allowance_npr": "50",
        }
    )
    routing = Mock()
    routing.matrix.return_value = ((Leg(0, 0), Leg(10, 5000)), (None, Leg(0, 0)))
    line = ((85, 27), (85.01, 27.4), (85, 28))
    routing.geometry.return_value = line
    result = generate_itinerary(payload, request, db, routing)
    assert result.status == "partial"
    assert [s.destination_id for d in result.days for s in d.stops] == ["A", "B"]
    assert result.days[0].stops[0].fit_score == 1
    assert result.days[1].stops[0].duration_source == "catalog"
    assert result.days[1].route_line == line
    assert result.total_travel_minutes == 10 and result.total_visit_minutes == 60
    assert result.total_distance_metres == 5000 and result.estimated_total_npr == 100
    assert "every trip day" in result.expense_assumption
    reasons = {item.destination_id: item.reason for item in result.unassigned}
    assert len(reasons) == 4
    assert "duration" in reasons["NO_MINUTES"]
    assert "coordinates" in reasons["NO_POINT"]
    assert (
        "ineligible" in reasons["OFF_SEASON"] and "unavailable" in reasons["INACTIVE"]
    )
    routing.geometry.assert_called_once_with(((85, 27), (85, 28)))
