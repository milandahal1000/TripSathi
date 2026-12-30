from unittest.mock import patch

import numpy as np
import pytest
from fastapi.testclient import TestClient

from main import app
from recommendations import budget_fit, hybrid_rank, rank
from trips import TripRequest

trip = TripRequest(
    origin="Kathmandu",
    days=2,
    party_size=2,
    budget_npr=15000,
    interests=["nature", "wildlife"],
    preferences="private note",
)
profiles = {
    "D02": {
        "name": "Forest",
        "tags": ["nature", "wildlife"],
        "description": "Jungle",
        "activities": {"Jeep safari": {"wildlife"}},
    },
    "D01": {
        "name": "Village",
        "tags": ["nature"],
        "description": "Trail",
        "activities": {"Hike": {"hiking"}},
    },
    "D03": {
        "name": "Lake",
        "tags": ["nature"],
        "description": "Banks",
        "activities": {},
    },
}


class Encoder:
    def encode(self, text):
        assert "nature, wildlife" in text and "private note" in text
        return np.array([1, 0])

    def destination(self, text):
        if text.startswith("Forest"):
            assert "Jungle" in text and "wildlife" in text and "Jeep safari" in text
            return np.array([0, 1])
        return np.array([1, 0])


def test_cosine_and_overlap_are_independent_and_ties_use_id():
    result = rank(trip, profiles, Encoder())
    assert [r["id"] for r in result["semantic"]] == ["D01", "D03", "D02"]
    assert [r["id"] for r in result["baseline"]] == ["D02", "D01", "D03"]
    forest = result["baseline"][0]
    assert forest["cosine"] == 0
    assert forest["matched_interests"] == ["nature", "wildlife"]
    assert forest["examples"] == ["Jeep safari"]
    assert "private note" not in str(result)


def test_offline_api_only_scores_available_places_and_preserves_privacy():
    with (
        patch("main.MiniLM", side_effect=OSError),
        patch("main.engine"),
        patch("main.validate_trip", return_value={"available_ids": ["D02"]}),
        patch("main.catalog_profiles", return_value={"D02": profiles["D02"]}) as load,
        TestClient(app) as client,
    ):
        body = {**trip.model_dump(), "preferences": trip.preferences}
        response = client.post("/api/recommendations", json=body)
        assert response.status_code == 200
        assert load.call_args.args[1] == ["D02"]
        result = response.json()["rankings"]
        assert result["semantic"] is None
        assert result["hybrid"] == []  # No timed services in the mocked catalog.
        assert result["baseline"][0]["overlap"] == 2
        assert "private note" not in response.text
        for fields in ({"days": 0}, {"destination_id": "D01"}, {"budget_npr": 0}):
            response = client.post("/api/recommendations", json={**body, **fields})
            assert response.status_code == 422
            assert "private note" not in response.text


@pytest.mark.parametrize(
    "status,high,value",
    [
        ("within", 15000, 1),
        ("range", 16000, 0.5),
        ("over", 20000, 0),
        ("incomplete", 15000, 0.25),
        ("incomplete", 15001, 0),
        ("incomplete", None, 0),
    ],
)
def test_budget_signal(status, high, value):
    assert budget_fit({"status": status, "high": high}, trip.budget_npr) == value


@pytest.mark.parametrize(
    "low,high,missing,score",
    [
        (0, 100, False, 0.5),
        (100, 101, False, 0.25),
        (101, 110, False, 0),
        (0, 100, True, 0.125),
        (90, 110, True, 0),
    ],
)
def test_simulated_budget(low, high, missing, score):
    assert (
        budget_fit(
            {
                "simulated": True,
                "unresolved": ["permit"] if missing else [],
                "low": low,
                "high": high,
                "status": "incomplete",
            },
            100,
        )
        == score
    )


def test_hybrid_weights_ties_and_budget_order():
    matches = rank(trip, profiles, Encoder())["baseline"]
    matches = [{**m, "cosine": 1.01} for m in matches if m["id"] != "D02"]
    plans = {
        row["id"]: {
            "days": [
                {"events": [{"kind": "activity"}]},
                {"events": [{"kind": "free"}]},
            ],
            "charges": [
                {
                    "name": "Activities",
                    "incomplete": False,
                    "lines": [{"id": "A14", "low": 1000}],
                }
            ],
            "summary": {"status": "within"},
        }
        for row in matches
    }
    options = {ref: {"activities": {"A14": {"tags": ["wildlife"]}}} for ref in plans}
    first, second = hybrid_rank(trip, matches[::-1], plans, options)
    assert [first["id"], second["id"]] == ["D01", "D03"]
    assert first["score"] == second["score"] == pytest.approx(0.8)
    assert first["components"] == {
        "semantic": 1,
        "interests": 0.5,
        "budget": 1,
        "activities": 0.5,
        "duration": 0.5,
        "completeness": 1,
    }
    plans["D01"]["summary"]["status"] = "over"
    first, second = hybrid_rank(trip, matches, plans, options)
    assert first["id"] == "D03"
    assert second["score"] == pytest.approx(0.65)
    assert "private note" not in str(first)


def test_offline_hybrid_requires_tag_or_scheduled_activity():
    wildlife = trip.model_copy(update={"interests": ["wildlife"]})
    matches = rank(wildlife, profiles, None)["baseline"]
    plans = {
        ref: {
            "days": [{"events": [{"kind": "activity"}]}] * 2,
            "charges": [
                {
                    "name": "Activities",
                    "incomplete": True,
                    "lines": [{"id": "A14", "low": 0}, {"id": None, "low": None}],
                }
            ],
            "summary": {"status": "incomplete", "high": 0},
        }
        for ref in ("D01", "D03")
    }
    plans["D02"] = {"days": [], "summary": {"status": "unavailable"}}
    options = {
        "D01": {"activities": {"A14": {"tags": ["wildlife"]}}},
        "D03": {"activities": {"A14": {"tags": ["nature"]}}},
    }
    (row,) = hybrid_rank(wildlife, matches, plans, options)
    assert row["id"] == "D01"
    assert row["components"]["semantic"] is None
    assert row["components"]["completeness"] == 0.5
    assert row["score"] == pytest.approx((15 * 0.25 + 10 + 10 + 5 * 0.5) / 60)
    assert row["activity_interests"] == ["wildlife"]
    assert row["missing_categories"] == ["Activities"]
    assert len(row["scheduled_activities"]) == 1
