"""Deterministic greedy insertion for a trip with an overnight carry-over location."""

from dataclasses import dataclass
from typing import Literal

from app.services.routing.openrouteservice import Coordinate, Leg

Travel = dict[tuple[Coordinate, Coordinate], Leg]
NO_ROUTE = "No available driving route connects this visit to a feasible day."
NO_TIME = "Driving and visit time cannot fit within the daily time limit."


@dataclass(frozen=True)
class Stop:
    id: str
    name: str
    point: Coordinate
    minutes: int
    score: float
    duration_source: Literal["traveler", "catalog"]


def leg_between(start: Coordinate, end: Coordinate, travel: Travel) -> Leg | None:
    return Leg(0, 0) if start == end else travel.get((start, end))


def measure(routes: list[list[Stop]], origin: Coordinate, travel: Travel, limit: int):
    """Insertions can change the following day's first leg as well as their own day."""
    position = origin
    driving = 0
    for route in routes:
        elapsed = 0
        for stop in route:
            leg = leg_between(position, stop.point, travel)
            if leg is None:
                return None, NO_ROUTE
            elapsed += leg.minutes + stop.minutes
            if elapsed > limit:
                return None, NO_TIME
            driving += leg.minutes
            position = stop.point
    return driving, None


def schedule(
    stops: list[Stop], origin: Coordinate, travel: Travel, days: int, limit: int
):
    routes: list[list[Stop]] = []
    remaining = {stop.id: stop for stop in stops}
    driving = 0
    while remaining:
        best = None
        omitted = {}
        for stop in remaining.values():
            reason = NO_ROUTE
            # Empty days have the same starting point. Only try the first empty day.
            for day in range(min(len(routes) + 1, days)):
                current = routes[day] if day < len(routes) else []
                for pos in range(len(current) + 1):
                    candidate = routes.copy()
                    candidate[day : day + 1] = [current[:pos] + [stop] + current[pos:]]
                    minutes, failure = measure(candidate, origin, travel, limit)
                    if minutes is None:
                        if failure == NO_TIME:
                            reason = NO_TIME
                        continue
                    rank = (-stop.score, minutes - driving, stop.id, day, pos)
                    if best is None or rank < best[0]:
                        best = (rank, candidate, minutes, stop.id)
            omitted[stop.id] = reason
        if best is None:
            return routes, omitted
        _, routes, driving, chosen = best
        del remaining[chosen]
    return routes, {}
