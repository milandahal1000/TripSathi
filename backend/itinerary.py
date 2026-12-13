"""Day plans in Nepal local time. Stable workbook IDs select compatible options."""

from math import ceil

from costs import ROOM_SIZE, Budget

# Outbound and return are separate products. Only the two demo bases have
# room allowances with a documented occupancy assumption.
ROUTES = {
    "D01": ("Charikot", "T01", "T02", "H09", "M03"),
    "D02": ("Sauraha", "T07", "T08", "H10", "M02"),
    "D03": ("Pokhara", "T15", "T16", None, "M04"),
    "D05": ("Lumbini", "T19", "T20", None, None),
    "D07": ("Bhaktapur", "T23", None, None, None),
    "D08": ("Janakpur", "T24", "T25", None, None),
}

# Only these excursions need a separate visitor tariff. Safari packages include entry.
ENTRY = {
    "D05": ("Lumbini site entry", ("A25", "A26", "A27")),
    "D07": ("Old town admission", ("A33", "A34")),
}

GAPS = {
    "D04": "Confirm the trip to Bandipur, the uphill connection if traveling via Dumre, and the return time and fare.",
    "D06": "Nagarkot needs both bus times via Kamalbinayak and a return service, or a timed car quote.",
    "D09": "The Pokhara–Ghandruk transfer, final walk and return leg need times and quotes. A trek to Landruk needs separate walking stages.",
    "D10": "The road ends at Syabrubesi. Confirm the trek stages to Langtang village and Kyanjin Gompa, rest days, guide, permits, overnight stops and return stages.",
}


class ScheduleGap(Exception):
    """A required time or connection cannot be supported by this catalog."""


def minutes(t):
    return t.hour * 60 + t.minute


def clock(value):
    return f"{value // 60:02}:{value % 60:02}"


class Day:
    def __init__(self, number):
        self.number = number
        self.events = []
        self.end = 0
        self.title = "Free time"

    def add(self, start, duration, kind, name, note="", *, variable_end=False):
        if start < self.end or duration <= 0 or start + duration > 24 * 60:
            raise ScheduleGap(
                f"{name} does not fit on day {self.number}. Allow more time or choose another destination."
            )
        self.end = start + duration
        self.events.append(
            {
                "start": clock(start),
                "end": None if variable_end else clock(self.end),
                "kind": kind,
                "name": name,
                "note": note,
            }
        )


def travel(day, budget, service, origin, endpoint, *, returning=False):
    legs = service["legs"] if service else []
    if not legs or legs[0]["origin"] != origin or legs[-1]["endpoint"] != endpoint:
        raise ScheduleGap(
            f"No confirmed route from {origin} to {endpoint}. Check the catalog before planning."
        )
    for leg in legs:
        if leg["origin"] != origin:
            raise ScheduleGap("A transfer between route legs is missing.")
        default_start = 6 * 60 if service["id"] == "T11" else 7 * 60
        start = (
            minutes(leg["departure"])
            if leg["departure"]
            else max(day.end, default_start)
        )
        duration = leg["max_minutes"]
        notes = [service["mode"]]
        if not leg["departure"]:
            notes.append("Assumed departure")
        if not duration:
            # Explicit road allowances, never a timetable or a reverse fare.
            duration = {"T11": 360, "T23": 90}.get(service["id"])
            if not duration:
                raise ScheduleGap(
                    f"Travel time from {origin} to {leg['endpoint']} is missing."
                )
            notes.append("Provisional road time")
        elif leg["min_minutes"] != duration:
            notes.append("Longer travel allowance used")
        if returning and not day.events:
            day.add(
                start - 30,
                30,
                "stay",
                "Check out and walk to the departure point",
                "Allow 30 minutes from a central stay.",
            )
        day.add(
            start,
            duration,
            "transport",
            f"{origin} to {leg['endpoint']}",
            " · ".join(notes),
        )
        origin = leg["endpoint"]
    budget.charge(day.number, "Transport", service["route"], service)


def visit(day, budget, activities, ref, earliest, *, walk=15):
    activity = activities.get(ref)
    if not activity:
        raise ScheduleGap(f"Activity {ref} is missing from the catalog.")
    start = max(day.end + walk, earliest)
    if activity["start_times"]:
        start = next(
            (t for t in sorted(map(minutes, activity["start_times"])) if t >= start),
            None,
        )
        if start is None:
            raise ScheduleGap(
                f"No departure for {activity['name']} fits after arrival. Add a day."
            )
    elif ref in {"A14", "A15"}:
        raise ScheduleGap("Confirm the safari departure before planning this day.")
    duration = activity["minutes"]
    full_day = ref == "A15" and duration is None
    if not duration and not full_day:
        raise ScheduleGap(f"Confirm the duration for {activity['name']}.")
    notes = []
    if ref in {"A14", "A15"}:
        notes.append("Includes park entry and guide. Starting rate per person.")
        limit = activity["max_group"]
        if not limit or budget.trip.party_size > limit:
            raise ScheduleGap(
                f"{activity['name']} needs a confirmed group departure. Check capacity or split the party before booking."
            )
    if full_day:
        notes.append(
            "Reserved through sunset. Exact finish varies. Confirm the return walk, pickup and meal inclusions."
        )
    if not activity["start_times"]:
        notes.append("Suggested time. Confirm access locally.")
    if walk:
        day.add(
            start - walk,
            walk,
            "walk",
            "Walk to the meeting point",
            "Estimated from the local base.",
        )
    day.add(
        start,
        24 * 60 - start if full_day else duration,
        "activity",
        activity["name"],
        " ".join(notes),
        variable_end=full_day,
    )
    if walk and not full_day:
        day.add(
            day.end, walk, "walk", "Walk back to the local base", "Planning allowance."
        )
    budget.charge(day.number, "Activities", activity["name"], activity)


def excursions(ref, trip, days, budget, activities):
    first = days[0]
    if ref == "D01":
        first.title = "Outbound & Charikot bazaar"
        first.add(
            first.end,
            60,
            "walk",
            "Explore Charikot bazaar",
            "Self-guided town walk. No paid sites included.",
        )
        if trip.days >= 3:
            days[1].title = "Dolakha Bhimsen Temple"
            visit(days[1], budget, activities, "A05", 10 * 60, walk=90)
    elif ref == "D02":
        first.title = "Outbound & Rapti riverfront"
        if trip.days == 2:
            first.title = "Outbound & afternoon safari"
            visit(first, budget, activities, "A14", first.end)
        else:
            visit(first, budget, activities, "A10", 16 * 60 + 15)
            culture_only = "culture" in trip.interests and not {
                "wildlife",
                "adventure",
                "nature",
            }.intersection(trip.interests)
            if culture_only:
                days[1].title = "Tharu culture"
                visit(days[1], budget, activities, "A11", 10 * 60)
            else:
                limit = activities.get("A14", {}).get("max_group") or 0
                tour = (
                    "A15"
                    if "adventure" in trip.interests or trip.party_size > limit
                    else "A14"
                )
                days[1].title = (
                    "Canoe & jungle safari" if tour == "A15" else "Chitwan jeep safari"
                )
                visit(days[1], budget, activities, tour, 6 * 60)
            if trip.days >= 4 and "culture" in trip.interests and not culture_only:
                days[2].title = "Tharu culture"
                visit(days[2], budget, activities, "A11", 10 * 60)
    elif ref == "D03":
        first.title = "Outbound & Phewa Lake"
        visit(first, budget, activities, "A18", 16 * 60)
    elif ref == "D05":
        days[1].title = "Monastic Zone"
        visit(days[1], budget, activities, "A28", 10 * 60, walk=30)
    elif ref == "D07":
        first.title = "Bhaktapur old town"
        visit(first, budget, activities, "A35", 10 * 60)
        visit(first, budget, activities, "A36", 11 * 60 + 30)
        if "food" in trip.interests:
            visit(first, budget, activities, "A48", 14 * 60)
    elif ref == "D08":
        day = days[1] if trip.days > 2 else first
        day.title = "Janaki Mandir"
        visit(day, budget, activities, "A37", 10 * 60)


def schedule(trip, ref, options, car, entry_id):
    if ref not in ROUTES:
        raise ScheduleGap(GAPS.get(ref, "Route times and prices need confirmation."))
    hub, outbound, inbound, room, meal = ROUTES[ref]
    if ref == "D02":
        if car:
            outbound = "T11"
        elif trip.days == 2:
            outbound = "T09"
    services = options["transport"]
    stays = options["stays_and_meals"]
    days = [Day(i + 1) for i in range(trip.days)]
    first, last = days[0], days[-1]
    budget = Budget(trip)
    first.title = "Outbound to " + hub
    travel(first, budget, services.get(outbound), "Kathmandu", hub)
    if ref == "D05" and trip.days < 3:
        raise ScheduleGap(
            "Allow at least three days for both long bus journeys and a visit to Lumbini."
        )
    if inbound and trip.days == 1:
        raise ScheduleGap(
            f"The round trip to {hub} leaves no usable visit on the listed services. Choose at least two days."
        )
    nights = trip.days - 1
    if nights:
        lodging = stays.get(room)
        rooms = ceil(trip.party_size / ROOM_SIZE) if lodging else None
        note = (
            f"{rooms} room{'s' if rooms != 1 else ''} for {nights} night{'s' if nights != 1 else ''}. Assume two travelers per room."
            if rooms
            else "Confirm a property, room count and nightly rate."
        )
        first.add(
            first.end, 30, "stay", f"Walk to your stay and check in at {hub}", note
        )
        budget.charge(
            1,
            "Lodging",
            f"{rooms} room{'s' if rooms != 1 else ''} × {nights} night{'s' if nights != 1 else ''}"
            if rooms
            else f"Stay in {hub}",
            lodging,
            counts=[1] * nights,
            reason=None
            if lodging
            else "A verified room allowance and occupancy are missing.",
        )
        last.title = "Return to Kathmandu"
    meal_counts = [1] if not nights else [2] + [3] * (trip.days - 2) + [2]
    budget.charge(
        1,
        "Meals",
        f"{sum(meal_counts)} meal{'s' if nights else ''} per traveler",
        stays.get(meal),
        counts=meal_counts,
        reason=None if stays.get(meal) else "Confirm a local price per meal.",
    )
    entry_options = []
    if ref in ENTRY:
        name, ids = ENTRY[ref]
        for key in ids:
            entry = options["activities"].get(key)
            if (
                entry
                and entry["charge_unit"] == "Person / entry"
                and entry["visitor_category"]
            ):
                entry_options.append({"id": key, "category": entry["visitor_category"]})
        if entry_id and entry_id not in {e["id"] for e in entry_options}:
            raise ScheduleGap(
                "This admission tariff is no longer listed. Review the destination rates."
            )
        admission = options["activities"].get(entry_id)
        if admission:
            name += " · " + admission["visitor_category"]
        budget.charge(
            2 if ref == "D05" else 1,
            "Activities",
            name,
            admission,
            reason=None
            if admission
            else "Confirm the admission rate for each eligible visitor.",
        )
    excursions(ref, trip, days, budget, options["activities"])
    if inbound:
        travel(last, budget, services.get(inbound), hub, "Kathmandu", returning=True)
    else:
        start = 16 * 60 if not nights else 9 * 60
        last.add(
            start - 30,
            30,
            "walk",
            "Get ready for the return transfer",
            "Allow time for checkout or pickup.",
        )
        last.add(
            start,
            90,
            "transport",
            "Bhaktapur to Kathmandu",
            "Provisional road time. Confirm pickup and return fare.",
        )
        budget.charge(
            trip.days,
            "Transport",
            "Bhaktapur to Kathmandu",
            reason="No return service is listed. Request a separate quote.",
        )
    for day in days:
        if not day.events:
            day.add(
                9 * 60,
                8 * 60,
                "free",
                f"Free time in {hub}",
                "No scheduled excursion. Extra transport and activities are outside the estimate.",
            )
    return {
        "summary": budget.summary(),
        "days": [
            {"day": d.number, "title": d.title, "events": d.events, **cost}
            for d, cost in zip(days, budget.daily, strict=True)
        ],
        "charges": budget.categories(),
        "entry_options": entry_options,
        "car": car,
        "can_switch": ref == "D02" and "T11" in services,
    }


def build_plan(trip, ref, options, *, car=False, entry_id=None):
    try:
        return schedule(trip, ref, options, car, entry_id)
    except ScheduleGap as error:
        return {
            "summary": {
                "status": "unavailable",
                "reason": str(error),
                "low": None,
                "high": None,
            },
            "days": [],
            "charges": [],
            "entry_options": [],
            "car": car,
            "can_switch": False,
        }
