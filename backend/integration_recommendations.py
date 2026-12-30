"""Run explicitly with the prepared model and seeded local database."""

import json
from pathlib import Path

from fastapi.testclient import TestClient

from main import app, engine
from recommendations import catalog_profiles, destination_text


def test_reference_profiles():
    cases = json.loads(Path("data/reference_profiles.json").read_text())
    assert len({case["id"] for case in cases}) == len(cases) == 6
    with TestClient(app) as client:
        model = app.state.model
        assert model is not None, "Run python minilm.py before the live model checks"
        cache = model.destination.cache_info
        assert cache().misses == 10
        extra = json.loads(Path("data/planner_profiles.json").read_text())
        extra += json.loads(Path("data/trek_profiles.json").read_text())
        assert len({case["id"] for case in cases + extra}) == len(cases) + len(extra)
        for case in cases + extra:
            trip = case["trip"]
            response = client.post("/api/recommendations", json=trip)
            assert response.status_code == 200
            assert trip["preferences"] not in response.text
            result = response.json()
            assert sorted(result["estimates"]) == result["available_ids"]
            hybrid = result["rankings"]["hybrid"]
            assert hybrid == sorted(hybrid, key=lambda r: (-r["score"], r["id"]))
            assert sorted(r["id"] for r in hybrid) == sorted(
                ref
                for ref, summary in result["estimates"].items()
                if summary["status"] != "unavailable"
            )
            for ref, estimate in result["estimates"].items():
                direct = client.post(
                    "/api/itineraries", json={**trip, "destination_id": ref}
                )
                plan = direct.json()["plan"]
                assert plan["summary"] == estimate
                if plan["days"]:
                    row = next(r for r in hybrid if r["id"] == ref)
                    assert row["budget_status"] == estimate["status"]
                    assert row["examples"] == row["scheduled_activities"][:2]
                    assert set(row["scheduled_activities"]) <= {
                        e["name"]
                        for day in plan["days"]
                        for e in day["events"]
                        if e["kind"] == "activity"
                    }
                    assert 0 <= row["score"] <= 1
            grades = case["grades"]
            assert set(grades) == set(result["available_ids"])
            assert set(grades.values()) <= {0, 1, 2} and 2 in grades.values()
            for method, key in [("semantic", "cosine"), ("baseline", "overlap")]:
                ranked = result["rankings"][method]
                assert sorted(r["id"] for r in ranked) == sorted(grades)
                assert ranked == sorted(ranked, key=lambda r: (-r[key], r["id"]))
                assert all(-1 <= r["cosine"] <= 1 for r in ranked)
                print(case["id"], method, [r["id"] for r in ranked[:3]])

        short = {**cases[0]["trip"], "preferences": ""}
        rankings = client.post("/api/recommendations", json=short).json()["rankings"]
        assert rankings["hybrid"][0]["id"] == "D02"
        first = rankings["semantic"][0]
        assert first["id"] == "D02"
        assert "Half-day shared jeep safari" in first["examples"]
        assert cache().misses == 10

        with engine.connect() as connection:
            place = catalog_profiles(connection, ["D01"])["D01"]
        before = model.destination(destination_text(place))
        place["description"] += " New walking trail."
        after = model.destination(destination_text(place))
        assert cache().misses == 11
        assert before.shape == (384,) and (after != before).any()
