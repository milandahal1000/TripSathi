"""Compare the three card lists against the seeded local API and pinned model."""

import argparse
import json
import sys
from math import log2
from pathlib import Path
from statistics import mean, median
from time import perf_counter
from unittest.mock import patch

from fastapi.testclient import TestClient

from catalog import planning_options
from main import app
from minilm import MODEL, REVISION

DATA = Path(__file__).parent / "data"
METHODS = {
    "semantic": "AI Match",
    "baseline": "Shared Interests",
    "hybrid": "Best Match",
}
GROUPS = {
    "Original profiles": "reference_profiles.json",
    "Additional profiles": "planner_profiles.json",
    "Trekking profiles": "trek_profiles.json",
}


def score(ids, grades):
    """Precision and exponential-gain nDCG at three. Empty slots receive zero."""

    def dcg(values):
        return sum((2**value - 1) / log2(i + 2) for i, value in enumerate(values[:3]))

    top = [grades[ref] for ref in ids[:3]]
    ideal = dcg(sorted(grades.values(), reverse=True))
    return sum(value >= 1 for value in top) / 3, dcg(top) / ideal if ideal else 0.0


def compare(result, grades, *, planner, exclude=()):
    estimates = result["estimates"]
    if set(grades) != set(estimates) or any(
        type(g) is not int or g not in (0, 1, 2) for g in grades.values()
    ):
        raise ValueError("Each destination requires one grade from 0 to 2.")
    eligible = {
        ref: grade
        for ref, grade in grades.items()
        if not planner
        or (estimates[ref]["status"] != "unavailable" and ref not in exclude)
    }
    scores = {}
    for method in METHODS:
        if method == "hybrid" and not planner:
            continue
        ranking = result["rankings"][method]
        if ranking is None:
            raise RuntimeError(
                "MiniLM is offline. Prepare the pinned model before evaluating."
            )
        expected = (
            grades
            if method != "hybrid"
            else [
                ref
                for ref, estimate in estimates.items()
                if estimate["status"] != "unavailable"
            ]
        )
        if sorted(row["id"] for row in ranking) != sorted(expected):
            raise ValueError(f"{method} must cover its candidates exactly once.")
        # Match the card list. A method can abstain, but the ideal order is shared.
        top = [
            row["id"]
            for row in ranking
            if row["id"] in eligible
            and (not planner or method != "baseline" or row["overlap"] > 0)
        ][:3]
        scores[method] = (top, *score(top, eligible))
    return scores


def eight_routes(connection, ids):
    """Recreate the earlier missing quotes and unavailable trek connections."""
    options = planning_options(connection, ids)
    for ref in ("D09", "D10"):
        if ref in options:
            options[ref]["transport"].clear()
    for ref in ("D04", "D06"):
        if ref in options:
            options[ref]["stays_and_meals"].clear()
            for kind in ("transport", "activities"):
                for item in options[ref][kind].values():
                    item.pop("simulation", None)
    return options


def evaluate(*, timings=False):
    results = {}
    elapsed = {8: [], 10: []}
    with TestClient(app) as client:
        for group, filename in GROUPS.items():
            cases = json.loads((DATA / filename).read_text())
            if not cases or len({case["id"] for case in cases}) != len(cases):
                raise ValueError("Expected distinct reference cases.")
            results[group] = {}
            for case in cases:
                pair = {}
                for count in [8, 10] if len(results[group]) % 2 == 0 else [10, 8]:
                    loader = eight_routes if count == 8 else planning_options
                    with patch("main.planning_options", loader):
                        start = perf_counter()
                        response = client.post(
                            "/api/recommendations", json=case["trip"]
                        )
                        elapsed[count].append(1000 * (perf_counter() - start))
                    response.raise_for_status()
                    pair[count] = response.json()
                results[group][case["id"]] = (pair, case["grades"])
    if timings:
        for count, times in elapsed.items():
            print(
                f"{count} routes, {len(times)} requests, median {median(times):.1f} ms, max {max(times):.1f} ms",
                file=sys.stderr,
            )
    scheduled = {
        ref
        for cases in results.values()
        for data, _ in cases.values()
        for ref, estimate in data[10]["estimates"].items()
        if estimate["status"] != "unavailable"
    }
    if scheduled != {f"D{i:02}" for i in range(1, 11)}:
        raise ValueError(
            "Expected ten supported routes. Check the database and run seed.py."
        )
    return results


def report(results):
    yield "# TripSathi recommendation comparison"
    yield ""
    yield f"Model `{MODEL}` at `{REVISION}`."
    yield ""
    yield "See the [evaluation procedure](../README.md#simulated-estimates) and [previous eight-route report](hybrid-results.md)."
    yield "Grades measure interest fit. Percentages use displayed cards. Only trips without simulated or missing costs can count as within budget. Simulated and missing costs can overlap."
    yield "Reach counts distinct destinations in the top three across the group."
    groups = {
        "All profiles": {
            name: pair for cases in results.values() for name, pair in cases.items()
        },
        **results,
    }
    for group, cases in groups.items():
        yield ""
        yield "## " + group
        yield ""
        yield "| Routes | Method | P@3 | nDCG@3 | Cards | Within budget | Missing costs | Simulated | Reach |"
        yield "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"
        expanded = {}
        for routes in (8, 10):
            scores = {
                name: compare(data[routes], grades, planner=True)
                for name, (data, grades) in cases.items()
            }
            if routes == 10:
                expanded = scores
            for key, label in METHODS.items():
                picks = [
                    (name, ref) for name, row in scores.items() for ref in row[key][0]
                ]
                estimates = [
                    cases[name][0][routes]["estimates"][ref] for name, ref in picks
                ]
                count = len(estimates)
                reach = len({ref for _, ref in picks})
                rates = [
                    f"{number / count:.1%}" if count else "—"
                    for number in (
                        sum(e["status"] == "within" for e in estimates),
                        sum(
                            e["status"] == "incomplete"
                            and bool(e.get("unresolved", True))
                            for e in estimates
                        ),
                        sum(bool(e.get("simulated")) for e in estimates),
                    )
                ]
                precision = mean(row[key][1] for row in scores.values())
                ndcg = mean(row[key][2] for row in scores.values())
                yield f"| {routes} | {label} | {precision:.4f} | {ndcg:.4f} | {count} | {rates[0]} | {rates[1]} | {rates[2]} | {reach} |"
        if group == "All profiles":
            continue
        yield ""
        yield "### Ten-route picks"
        yield ""
        yield "| Profile | AI Match | Shared Interests | Best Match |"
        yield "| --- | --- | --- | --- |"
        for name, row in expanded.items():
            picks = [", ".join(row[method][0]) or "—" for method in METHODS]
            yield "| " + " | ".join([name, *picks]) + " |"
        yield ""
        yield "### Full catalog before schedule filtering"
        yield ""
        yield "| Method | P@3 | nDCG@3 |"
        yield "| --- | ---: | ---: |"
        full = [
            compare(data[10], grades, planner=False) for data, grades in cases.values()
        ]
        for key in ("semantic", "baseline"):
            precision = mean(row[key][1] for row in full)
            ndcg = mean(row[key][2] for row in full)
            yield f"| {METHODS[key]} | {precision:.4f} | {ndcg:.4f} |"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--timings", action="store_true", help="Print API timing to stderr."
    )
    args = parser.parse_args()
    print("\n".join(report(evaluate(timings=args.timings))))
