"""Run the planner against a fresh copy of the seed data without a database or model."""

import json
from datetime import time
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from itinerary import build_plan
from main import app, engine
from seed import catalog_rows
from trips import TripRequest
from workbook import SNAPSHOT

TRIP = {
    "origin": "Kathmandu",
    "days": 3,
    "party_size": 4,
    "budget_npr": 60000,
    "interests": ["nature", "wildlife"],
    "preferences": "private note",
}


@pytest.fixture
def options():
    data = catalog_rows(json.loads(SNAPSHOT.read_text()))
    prices = {r["id"]: r for r in data["prices"]}
    result = {
        name: {r["id"]: {**r, **prices[r["id"]]} for r in data[name]}
        for name in ("transport", "activities", "stays_and_meals")
    }
    for leg in data["route_legs"]:
        result["transport"][leg["transport_id"]].setdefault("legs", []).append(leg)
    return result


def plan(options, ref="D02", car=False, entry_id=None, **changes):
    request = TripRequest(**{**TRIP, **changes})
    return build_plan(request, ref, options, car=car, entry_id=entry_id)


def lines(result):
    return {row["id"]: row for c in result["charges"] for row in c["lines"]}


@pytest.mark.parametrize(
    "people,rooms", [(1, 1), (2, 1), (3, 2), (4, 2), (5, 3), (7, 4)]
)
def test_chitwan_round_trip(options, people, rooms):
    result = plan(options, party_size=people)
    costs = lines(result)
    assert set(costs) == {"T07", "T08", "H10", "A10", "A14", "M02"}
    assert costs["T07"]["low"] == 1134 * people
    assert costs["T08"]["low"] == 873 * people
    assert costs["H10"]["quantity"] == rooms * 2
    assert costs["M02"]["quantity"] == people * 7
    assert costs["A10"]["low"] == 0
    assert costs["A14"]["low"] == 5927 * people
    assert (
        result["summary"]["low"]
        == (1134 + 873 + 5927 + 7 * 300) * people + rooms * 2 * 1800
    )
    assert (
        result["summary"]["high"]
        == (1134 + 873 + 5927 + 7 * 600) * people + rooms * 2 * 2600
    )
    assert result["days"][0]["events"][0]["end"] == "13:30"
    assert result["days"][-1]["events"][-1]["end"] == "13:00"


@pytest.mark.parametrize(
    "budget,status",
    [(58936, "within"), (58935, "range"), (47336, "range"), (47335, "over")],
)
def test_budget_edges(options, budget, status):
    s = plan(options, budget_npr=budget)["summary"]
    assert s["status"] == status
    assert s["shortfall"] == max(0, 47336 - budget)
    assert s["remaining"] == (0 if status == "within" else None)
    assert s["possible_overrun"] == (58936 - budget if status == "range" else None)
    assert s["per_person_high"] == 14734


def test_shared_transfer_and_quotes(options):
    assert lines(plan(options, car=True))["T11"]["quantity"] == 1
    costs = lines(plan(options, car=True, party_size=5))
    assert costs["T11"]["quantity"] == 2
    assert costs["T11"]["low"] == 2 * 19263
    assert costs["T08"]["low"] == 5 * 873
    options["transport"]["T11"]["capacity"] = None
    assert plan(options, car=True)["summary"]["status"] == "incomplete"
    options["stays_and_meals"].pop("H10")
    result = plan(options)
    assert result["summary"]["status"] == "incomplete"
    assert not result["summary"]["remaining"]
    assert result["days"][0]["incomplete"]


def test_charikot_allowances_and_unpriced_temple(options):
    solo = plan(options, "D01", party_size=1, days=2)
    assert solo["summary"]["low"] == 2 * 1069 + 1800 + 4 * 300
    assert solo["summary"]["high"] == 2 * 1069 + 2600 + 4 * 600
    group = plan(options, "D01")
    assert group["summary"]["status"] == "incomplete"
    assert group["summary"]["remaining"] is None
    assert lines(group)["A05"]["low"] is None
    (visit,) = group["days"][1]["events"]
    assert visit["leave_at"] == "08:30" and visit["start"] == "10:00"
    assert visit["end"] == "10:45" and visit["back_at"] == "12:15"
    assert visit["walk_minutes"] == 90 and visit["visit_minutes"] == 45
    assert plan(options, "D01", budget_npr=100)["summary"]["shortfall"] == 24052


def test_day_trip_admission_and_missing_return(options):
    result = plan(options, "D07", days=1)
    assert result["summary"]["status"] == "incomplete"
    assert result["summary"]["low"] is None
    assert result["days"][0]["low"] is None
    assert all(c["name"] != "Lodging" for c in result["charges"])
    assert len(result["entry_options"]) == 2
    ticket = plan(options, "D07", days=1, entry_id="A34")
    assert ticket["summary"]["low"] == 1800 * 4
    assert ticket["summary"]["status"] == "incomplete"
    assert "A33" not in lines(ticket)
    assert plan(options, "D05", entry_id="A25")["summary"]["status"] == "incomplete"


def test_bhaktapur_walk_goes_straight_between_squares(options):
    result = plan(options, "D07", days=2)
    ride, hotel, temple, square, lunch = result["days"][0]["events"]
    assert ride["end"] == hotel["start"] == "08:30"
    assert "Nyatapola" in temple["name"] and "Dattatreya" in square["name"]
    assert "back_at" not in temple and "back_at" not in square
    assert temple["leave_at"] == "09:45"
    assert temple["end"] == square["leave_at"] == "10:45"
    assert square["start"] == "11:00"
    assert square["end"] == lunch["start"] == "11:45"
    assert lunch["kind"] == "meal" and "overnight" in lunch["note"]

    outing = plan(options, "D07", days=1, interests=["food"])
    events = outing["days"][0]["events"]
    assert not any(e["kind"] == "stay" for e in events)
    assert "Juju Dhau" in events[-3]["name"]
    assert events[-3]["leave_at"] == events[-4]["end"]
    assert events[-3]["end"] <= events[-2]["start"] < events[-1]["start"]
    assert events[-1]["end"] == "17:30"
    meals = next(c for c in outing["charges"] if c["name"] == "Meals")
    assert [line["name"] for line in meals["lines"]] == ["1 meal per traveler"]


def test_no_impossible_or_duplicate_safari(options):
    assert plan(options, days=1)["summary"]["status"] == "unavailable"
    assert plan(options, "D01", days=1)["days"] == []
    assert plan(options, party_size=9)["days"] == []
    full = plan(options, party_size=8)
    assert "A15" in lines(full)
    assert full["days"][1]["events"][-1]["end"] is None
    short = plan(options, days=2)
    assert "T09" in lines(short)
    safari = short["days"][0]["events"][-1]
    assert safari["leave_at"] == "13:15" and safari["start"] == "13:30"
    assert safari["end"] == "17:00" and safari["back_at"] == "17:15"
    assert "visit_minutes" not in safari
    options["transport"]["T09"]["legs"][0]["departure"] = time(7, 30)
    assert plan(options, days=2)["days"] == []
    options["activities"]["A14"]["minutes"] = None
    assert plan(options)["days"] == []


def test_every_route_and_day_reconciles(options):
    for index in range(1, 11):
        for duration in (1, 2, 3, 4, 30):
            result = plan(options, f"D{index:02}", days=duration)
            summary = result["summary"]
            if not result["days"]:
                assert summary["status"] == "unavailable" and summary["reason"]
                continue
            assert len(result["days"]) == duration
            for day in result["days"]:
                end = "00:00"
                for event in day["events"]:
                    assert (
                        end <= event.get("leave_at", event["start"]) <= event["start"]
                    )
                    finish = event["end"] or "24:00"
                    end = event.get("back_at", finish)
                    assert event["start"] < finish <= end <= "24:00"
            for key in ("low", "high"):
                assert (
                    sum(d[key] or 0 for d in result["days"])
                    == sum(c[key] or 0 for c in result["charges"])
                    == (summary[key] or 0)
                )


@pytest.mark.parametrize(
    "change",
    [
        {},
        {"destination_id": "D02", "total": 0},
        {"destination_id": "D01", "outbound": "private_car"},
        {"destination_id": "D02", "entry_id": "A33"},
        {"destination_id": "D01", "party_size": 0},
        {"destination_id": "D02", "outbound": "helicopter"},
    ],
)
def test_invalid_plan_request(change):
    response = TestClient(app).post("/api/itineraries", json={**TRIP, **change})
    assert response.status_code == 422
    assert "private note" not in response.text


def test_api_down():
    with patch.object(
        engine,
        "connect",
        side_effect=OperationalError(None, None, Exception("internal")),
    ):
        response = TestClient(app).post(
            "/api/itineraries", json={**TRIP, "destination_id": "D01"}
        )
        assert response.status_code == 503
        assert "private note" not in response.text and "internal" not in response.text
