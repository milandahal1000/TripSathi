"""Reviewed exceptions to the workbook's one-leg route and time formats."""

import itertools
import re
from datetime import time

# Multiple legs share one price. A flight time never covers the ground transfer.
STOPS = {
    "Charikot to Kuri Bazaar and back": ["Charikot", "Kuri Bazaar", "Charikot"],
    "Kathmandu, Kuri, Bhimsen Temple, Kathmandu": [
        "Kathmandu",
        "Kuri",
        "Bhimsen Temple",
        "Kathmandu",
    ],
    "Kathmandu via Kamalbinayak to Nagarkot": ["Kathmandu", "Kamalbinayak", "Nagarkot"],
    "Kathmandu to Pokhara, then Ghandruk": ["Kathmandu", "Pokhara", "Ghandruk"],
}
MINUTES = {
    "6–8 h est.": (360, 480),
    "7–8 h listed": (420, 480),
    "Allow 1–2 h each way": (60, 120),
    "50 min to municipality": (50, 50),
}


def legs(option_id, route, travel_time, notes):
    stops = STOPS.get(route, re.split(" → | to ", route))
    if len(stops) < 2 or not all(stops):
        raise ValueError(f"{option_id} has an unrecognized route")
    departure = None
    low, high = MINUTES.get(travel_time, (None, None))
    if match := re.fullmatch(r"(\d+) h scheduled", travel_time or ""):
        low = high = int(match[1]) * 60
        if start := re.search(r"(\d\d:\d\d)–", notes):
            departure = time.fromisoformat(start[1])
    for index, (origin, endpoint) in enumerate(itertools.pairwise(stops), start=1):
        if travel_time == "About 20 min flight":
            low = high = 20 if endpoint == "Bharatpur" else None
        yield {
            "transport_id": option_id,
            "position": index,
            "origin": origin,
            "endpoint": endpoint,
            "departure": departure,
            "min_minutes": low,
            "max_minutes": high,
        }
