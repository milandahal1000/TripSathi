"""Reviewed exceptions to the workbook's one-leg route and time formats."""

import itertools
import re
from datetime import time

GHANDRUK = "https://www.himalayantrekquest.com/trips/ghandruk-trek-2-days"
LANGTANG = (
    "https://www.nepaltibetbhutan.com/langtang-valley/langtang-valley-trek-itinerary"
)
GHODATABELA = "https://merrimenttreks.com/blog/langtang-valley-trek-distance/"
PERMITS = "https://ntb.gov.np/en/plan-your-trip/before-you-come/"

# These are travel allowances for direct transfers. The workbook's T17/T21
# tariff references do not establish a capacity or a price for these trips.
BANDIPUR = "https://www.royalnepalholidays.com/2-days-bandipur-tour"
NAGARKOT = "https://www.easytransportnepal.com/"
TRANSFERS = (
    ("T34", "Ghandruk", "Pokhara → Kimche", "2.5–3 h est.", GHANDRUK),
    ("T35", "Ghandruk", "Kimche → Pokhara", "2.5–3 h est.", GHANDRUK),
    ("T36", "Langtang Valley", "Kathmandu → Syabrubesi", "7–9 h est.", LANGTANG),
    ("T37", "Langtang Valley", "Syabrubesi → Kathmandu", "7–9 h est.", LANGTANG),
    ("T30", "Bandipur", "Kathmandu → Bandipur Bazaar", "5–6 h est.", BANDIPUR),
    ("T31", "Bandipur", "Bandipur Bazaar → Kathmandu", "5–6 h est.", BANDIPUR),
    (
        "T32",
        "Nagarkot",
        "Kathmandu → Nagarkot",
        "1.5–2.5 h est.",
        NAGARKOT + "kathmandu-to-nagarkot-private-transfer",
    ),
    (
        "T33",
        "Nagarkot",
        "Nagarkot → Kathmandu",
        "1.5–2 h est.",
        NAGARKOT + "nagarkot-to-kathmandu-private-transfer",
    ),
)


TIMING_SOURCES = {ref: url for ref, _, _, _, url in TRANSFERS}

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
    "2.5–3 h est.": (150, 180),
    "7–9 h est.": (420, 540),
    "5–6 h est.": (300, 360),
    "1.5–2.5 h est.": (90, 150),
    "1.5–2 h est.": (90, 120),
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
