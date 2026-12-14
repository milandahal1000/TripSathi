"""Reproduce the Phase 6 comparison against the local API, catalog and model."""

import json
from math import log2
from pathlib import Path
from statistics import mean

from fastapi.testclient import TestClient

from main import app
from minilm import MODEL, REVISION

PROFILES = Path(__file__).parent / "data" / "reference_profiles.json"
METHODS = ("semantic", "baseline")
VIEWS = {"Planner cards": True, "Full catalog": False}


def score(ids, grades):
    """Precision and exponential-gain nDCG at three. Empty slots receive zero."""

    def dcg(values):
        return sum((2**value - 1) / log2(i + 2) for i, value in enumerate(values[:3]))

    top = [grades[ref] for ref in ids[:3]]
    ideal = dcg(sorted(grades.values(), reverse=True))
    return sum(value >= 1 for value in top) / 3, dcg(top) / ideal if ideal else 0.0


def compare(result, grades, *, planner):
    estimates = result["estimates"]
    if set(grades) != set(estimates) or any(
        type(g) is not int or g not in (0, 1, 2) for g in grades.values()
    ):
        raise ValueError("Each destination requires one grade from 0 to 2.")
    eligible = {
        ref: grade
        for ref, grade in grades.items()
        if not planner or estimates[ref]["status"] != "unavailable"
    }
    scores = {}
    for method in METHODS:
        ranking = result["rankings"][method]
        if ranking is None:
            raise RuntimeError(
                "MiniLM is offline. Prepare the pinned model before evaluating."
            )
        if sorted(row["id"] for row in ranking) != sorted(grades):
            raise ValueError(
                "The two rankings must cover every graded destination exactly once."
            )
        # Match the card list. A method can abstain, but the ideal order is shared.
        top = [
            row["id"]
            for row in ranking
            if row["id"] in eligible
            and (not planner or method != "baseline" or row["overlap"] > 0)
        ][:3]
        scores[method] = (top, *score(top, eligible))
    return scores


def evaluate():
    cases = json.loads(PROFILES.read_text())
    if not cases or len({case["id"] for case in cases}) != len(cases):
        raise ValueError("Expected distinct reference cases.")
    results = {title: {} for title in VIEWS}
    with TestClient(app) as client:
        for case in cases:
            response = client.post("/api/recommendations", json=case["trip"])
            response.raise_for_status()
            data = response.json()
            for title, planner in VIEWS.items():
                results[title][case["id"]] = compare(
                    data, case["grades"], planner=planner
                )
    return results


def report(results):
    yield "# TripSathi ranking results"
    yield ""
    yield f"Model `{MODEL}` at `{REVISION}`."
    yield ""
    yield "See the [test conditions](../README.md#phase-6-verification-and-ranking-evaluation) and [synthetic profiles](../backend/data/reference_profiles.json)."
    for title, cases in results.items():
        yield ""
        yield "## " + title
        yield ""
        yield "| Profile | MiniLM picks | P@3 | nDCG@3 | Tag picks | P@3 | nDCG@3 |"
        yield "| --- | --- | ---: | ---: | --- | ---: | ---: |"
        for name, pair in cases.items():
            cells = [name]
            for method in METHODS:
                ids, precision, ndcg = pair[method]
                cells.extend([", ".join(ids) or "—", f"{precision:.4f}", f"{ndcg:.4f}"])
            yield "| " + " | ".join(cells) + " |"
        cells = ["**Mean**"]
        for method in METHODS:
            cells.append("")
            for index in (1, 2):
                value = mean(pair[method][index] for pair in cases.values())
                cells.append(f"**{value:.4f}**")
        yield "| " + " | ".join(cells) + " |"


if __name__ == "__main__":
    print("\n".join(report(evaluate())))
