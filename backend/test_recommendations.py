from unittest.mock import patch

import numpy as np
from fastapi.testclient import TestClient

from main import app
from recommendations import rank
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
        assert result["baseline"][0]["overlap"] == 2
        assert "private note" not in response.text
        for fields in ({"days": 0}, {"destination_id": "D01"}, {"budget_npr": 0}):
            response = client.post("/api/recommendations", json={**body, **fields})
            assert response.status_code == 422
            assert "private note" not in response.text
