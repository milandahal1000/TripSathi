"""Assemble daily time, route and expense totals from the chosen feasible visits."""

from app.schemas.itineraries import (
    ItineraryRequest,
    ItineraryResult,
    Omission,
    PlannedDay,
    PlannedStop,
)
from app.services.itineraries.planner import Stop, leg_between, schedule
from app.services.routing.openrouteservice import (
    OpenRouteService,
    RouteNotFound,
    RoutingUnavailable,
)


def generate(
    payload: ItineraryRequest,
    stops: list[Stop],
    omissions: list[Omission],
    provider: OpenRouteService,
) -> ItineraryResult:
    days = payload.profile.trip_days
    total = payload.daily_allowance_npr * days
    original = payload.profile.budget_max_npr
    points = tuple(dict.fromkeys([payload.origin, *(stop.point for stop in stops)]))
    travel = {}
    routes = []
    missing = {}
    messages = []
    if total > original:
        missing = {
            stop.id: "The allowance for all trip days exceeds the original budget."
            for stop in stops
        }
    else:
        if len(points) > 1:
            try:
                grid = provider.matrix(points)
                travel = {
                    (start, end): leg
                    for start, row in zip(points, grid, strict=True)
                    for end, leg in zip(points, row, strict=True)
                    if leg is not None
                }
            except RoutingUnavailable as error:
                messages.append(str(error))
        routes, missing = schedule(
            stops, payload.origin, travel, days, payload.daily_limit_minutes
        )

    unassigned = [
        *omissions,
        *(
            Omission(destination_id=stop.id, name=stop.name, reason=missing[stop.id])
            for stop in stops
            if stop.id in missing
        ),
    ]
    output = []
    position = payload.origin
    geometry_available = True
    for number in range(1, days + 1):
        start = position
        path = [start]
        planned = []
        for stop in routes[number - 1] if number <= len(routes) else ():
            leg = leg_between(position, stop.point, travel)
            assert leg is not None  # schedule admitted this directed leg.
            planned.append(
                PlannedStop(
                    destination_id=stop.id,
                    name=stop.name,
                    coordinates=stop.point,
                    visit_minutes=stop.minutes,
                    duration_source=stop.duration_source,
                    travel_minutes=leg.minutes,
                    distance_metres=leg.metres,
                    fit_score=stop.score,
                )
            )
            position = stop.point
            if position != path[-1]:
                path.append(position)
        line = ()
        if len(path) > 1 and geometry_available:
            try:
                line = provider.geometry(tuple(path))
            except RouteNotFound as error:
                messages.append(f"Day {number} · {error}")
            except RoutingUnavailable as error:
                messages.append(
                    f"Map route unavailable. {error} "
                    "Driving totals use the route matrix."
                )
                geometry_available = False
        output.append(
            PlannedDay(
                number=number,
                start=start,
                stops=planned,
                travel_minutes=sum(s.travel_minutes for s in planned),
                visit_minutes=sum(s.visit_minutes for s in planned),
                distance_metres=sum(s.distance_metres for s in planned),
                estimated_cost_npr=payload.daily_allowance_npr,
                route_line=line,
            )
        )
    return ItineraryResult(
        status="infeasible" if not routes else "partial" if unassigned else "complete",
        days=output,
        unassigned=sorted(unassigned, key=lambda item: item.destination_id),
        original_budget_npr=original,
        estimated_total_npr=total,
        daily_limit_minutes=payload.daily_limit_minutes,
        total_visit_minutes=sum(d.visit_minutes for d in output),
        total_travel_minutes=sum(d.travel_minutes for d in output),
        total_distance_metres=sum(d.distance_metres for d in output),
        routing_messages=messages,
    )
