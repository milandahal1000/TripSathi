"""Synthetic planner fixtures with an independent exhaustive oracle for small trips."""

from itertools import combinations_with_replacement, permutations
from time import perf_counter_ns
from unittest.mock import Mock

import pytest
from pydantic import ValidationError

from app.schemas.itineraries import ItineraryRequest
from app.services.itineraries.generate import generate
from app.services.itineraries.planner import Stop, measure, schedule
from app.services.routing.openrouteservice import Leg, RouteNotFound, RoutingUnavailable

BASE, EAST, WEST = (85.0, 27.0), (85.1, 27.0), (84.9, 27.0)


def stop(key, minutes, score, point=BASE):
    return Stop(key, key, point, minutes, score, "traveler")


def payload(ids, days=2, **changes):
    fields = {
        "profile": {
            "interests": ["trekking"],
            "travel_month": 4,
            "trip_days": days,
            "budget_max_npr": 100,
            "budget_min_npr": 0,
        },
        "visits": [{"destination_id": i} for i in ids],
        "origin": BASE,
        "daily_allowance_npr": 50,
        "daily_limit_minutes": 60,
    }
    return ItineraryRequest.model_validate(fields | changes)


def optimal_fit(stops, travel, days, limit):
    """Enumerate ordered subsets and all day partitions, verifying every leg."""
    best = 0
    for count in range(1, len(stops) + 1):
        for ordered in permutations(stops, count):
            for ends in combinations_with_replacement(range(count + 1), days - 1):
                position = BASE
                start = 0
                feasible = True
                for end in (*ends, count):
                    elapsed = 0
                    for item in ordered[start:end]:
                        if position != item.point:
                            leg = travel.get((position, item.point))
                            if leg is None:
                                feasible = False
                                break
                            elapsed += leg.minutes
                        elapsed += item.minutes
                        position = item.point
                    if not feasible or elapsed > limit:
                        feasible = False
                        break
                    start = end
                if feasible:
                    best = max(best, sum(s.score for s in ordered))
    return best


@pytest.mark.parametrize(
    ("visits", "days", "limit", "greedy_fit", "optimum"),
    [
        (
            [stop("A", 90, 0.9), stop("B", 50, 0.6), stop("C", 50, 0.6)],
            1,
            100,
            0.9,
            1.2,
        ),
        ([stop("A", 50, 0.9, EAST), stop("B", 40, 0.8, WEST)], 2, 60, 1.7, 1.7),
        ([stop("A", 50, 0.9, EAST), stop("B", 60, 0.8, WEST)], 2, 60, 0.9, 0.9),
    ],
)
def test_greedy_against_exhaustive(visits, days, limit, greedy_fit, optimum):
    travel = {(BASE, EAST): Leg(10, 5000), (EAST, WEST): Leg(20, 8500)}
    before = perf_counter_ns()
    routes, missing = schedule(visits, BASE, travel, days, limit)
    greedy_ns = perf_counter_ns() - before
    before = perf_counter_ns()
    optimal = optimal_fit(visits, travel, days, limit)
    oracle_ns = perf_counter_ns() - before
    score = sum(s.score for day in routes for s in day)
    placed = [s.id for day in routes for s in day]
    assert len(placed) == len(set(placed))
    assert set(placed).isdisjoint(missing)
    assert set(placed) | set(missing) == {s.id for s in visits}
    assert measure(routes, BASE, travel, limit)[1] is None
    assert optimal == pytest.approx(optimum)
    assert score == pytest.approx(greedy_fit)
    assert schedule(visits[::-1], BASE, travel, days, limit) == (routes, missing)
    print(
        f"greedy={score:.2f} optimum={optimal:.2f} gap={optimal - score:.2f} "
        f"greedy_us={greedy_ns / 1000:.1f} exhaustive_us={oracle_ns / 1000:.1f}"
    )


def test_changed_end_of_day_invalidates_following_day():
    a, b, c = stop("A", 20, 1, EAST), stop("B", 40, 0.8, WEST), stop("C", 10, 0.5, BASE)
    travel = {
        (BASE, EAST): Leg(5, 100),
        (EAST, WEST): Leg(10, 100),
        (EAST, BASE): Leg(10, 100),
    }
    assert measure([[a], [b]], BASE, travel, 60) == (15, None)
    assert measure([[a, c], [b]], BASE, travel, 60)[0] is None


def test_original_budget_and_empty_days_are_charged_once():
    visits = [stop("A", 60, 1)]
    provider = Mock()
    result = generate(payload(["A"]), visits, [], provider)
    assert result.status == "complete" and result.estimated_total_npr == 100
    assert [day.estimated_cost_npr for day in result.days] == [50, 50]
    assert not result.days[1].stops
    result = generate(payload(["A"], daily_allowance_npr="50.01"), visits, [], provider)
    assert (
        result.status == "infeasible"
        and result.estimated_total_npr > result.original_budget_npr
    )
    assert "original budget" in result.unassigned[0].reason
    provider.matrix.assert_not_called()


def test_outage_preserves_colocated_stop_and_explains_omission():
    provider = Mock()
    provider.matrix.side_effect = RoutingUnavailable("Service unavailable.")
    visits = [stop("A", 60, 0.8), stop("B", 20, 0.9, EAST)]
    result = generate(payload(["A", "B"]), visits, [], provider)
    assert result.status == "partial" and result.routing_messages == [
        "Service unavailable."
    ]
    assert [s.destination_id for s in result.days[0].stops] == ["A"]
    assert [s.destination_id for s in result.unassigned] == ["B"]
    assert not any(d.route_line for d in result.days)
    provider.geometry.assert_not_called()


@pytest.mark.parametrize("isolated_failure", [True, False])
def test_unavailable_geometry_preserves_measured_driving_and_day_handoff(
    isolated_failure,
):
    provider = Mock()
    provider.matrix.return_value = (
        (Leg(0, 0), Leg(10, 5000), None),
        (None, Leg(0, 0), Leg(20, 8500)),
        (None, None, Leg(0, 0)),
    )
    provider.geometry.side_effect = (
        [RouteNotFound("No road."), (EAST, WEST)]
        if isolated_failure
        else RoutingUnavailable("Geometry unavailable.")
    )
    result = generate(
        payload(["A", "B"]),
        [stop("A", 50, 0.9, EAST), stop("B", 40, 0.8, WEST)],
        [],
        provider,
    )
    assert result.status == "complete"
    assert [d.start for d in result.days] == [BASE, EAST]
    assert [d.travel_minutes + d.visit_minutes for d in result.days] == [60, 60]
    assert result.total_distance_metres == 13500 and result.total_travel_minutes == 30
    assert result.routing_messages and not result.days[0].route_line
    assert result.days[1].route_line == ((EAST, WEST) if isolated_failure else ())
    assert provider.geometry.call_count == (2 if isolated_failure else 1)


@pytest.mark.parametrize(
    "updates",
    [
        {"visits": []},
        {"visits": [{"destination_id": "A"}] * 2},
        {"visits": [{"destination_id": "A", "visit_minutes": 0}]},
        {"origin": [185, 27]},
        {"daily_limit_minutes": 0},
        {"daily_allowance_npr": -1},
    ],
)
def test_invalid_requests(updates):
    with pytest.raises(ValidationError):
        payload(["A"], **updates)
