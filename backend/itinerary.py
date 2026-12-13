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

VISITS = {
    "A05": "Visit Dolakha Bhimsen Temple",
    "A10": "Stroll along the Rapti riverfront",
    "A11": "Visit the Tharu Cultural Museum",
    "A14": "Meet your guide for a shared jeep safari",
    "A15": "Meet your guide for canoeing and a jungle safari",
    "A18": "Explore Phewa Lake",
    "A28": "Visit the monasteries in Lumbini",
    "A35": "Walk to Nyatapola Temple in Taumadhi Square",
    "A36": "Continue to Dattatreya Square",
    "A37": "Visit Janaki Mandir",
    "A48": "Try Juju Dhau, Bhaktapur’s sweet yogurt",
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

    def add(
        self,
        start,
        duration,
        kind,
        name,
        note="",
        *,
        variable_end=False,
        walk=0,
        return_walk=False,
    ):
        # Keep the walks with their visit, but reserve both in the schedule.
        end = start + duration
        back = end + walk if return_walk else end
        if start - walk < self.end or duration <= 0 or back > 24 * 60:
            raise ScheduleGap(
                f"{name} does not fit on day {self.number}. Allow more time or choose another destination."
            )
        self.end = back
        event = {
            "start": clock(start),
            "end": None if variable_end else clock(end),
            "kind": kind,
            "name": name,
            "note": note,
        }
        if walk:
            event.update(leave_at=clock(start - walk), walk_minutes=walk)
        if return_walk:
            event["back_at"] = clock(back)
        self.events.append(event)
        return event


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
        if not duration:
            # Explicit road allowances, never a timetable or a reverse fare.
            duration = {"T11": 360, "T23": 90}.get(service["id"])
            if not duration:
                raise ScheduleGap(
                    f"Travel time from {origin} to {leg['endpoint']} is missing."
                )
        car = service["id"] in {"T11", "T23"}
        vehicle = "the minibus" if service["id"] in {"T24", "T25"} else "the bus"
        if car:
            vehicle = "a car"
        note = (
            "Confirm the pickup time and fare with your driver."
            if car
            else service["mode"] + "."
        )
        if not car and not leg["departure"]:
            note += " Check the departure time before you go."
        if returning and not day.events:
            day.add(
                start - 30,
                30,
                "stay",
                "Check out and head to the bus stop",
                "Allow 30 minutes to get there from your hotel.",
            )
        day.add(
            start,
            duration,
            "transport",
            f"Take {vehicle} from {origin} to {leg['endpoint']}",
            note,
        )
        origin = leg["endpoint"]
    budget.charge(day.number, "Transport", service["route"], service)


def visit(day, budget, activities, ref, earliest, *, walk=15, return_walk=True):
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
        notes.append("Ask your guide where to meet. Park entry is included.")
        limit = activity["max_group"]
        if not limit or budget.trip.party_size > limit:
            raise ScheduleGap(
                f"{activity['name']} needs a confirmed group departure. Check capacity or split the party before booking."
            )
    if full_day:
        notes.append("Expect to finish around sunset. Check whether lunch is included.")
    if ref == "A18":
        notes.append(
            "If you want a boat ride, ask about the fare and trip length first."
        )
    event = day.add(
        start,
        24 * 60 - start if full_day else duration,
        "activity",
        VISITS[ref],
        " ".join(notes),
        variable_end=full_day,
        walk=walk,
        return_walk=return_walk and not full_day,
    )
    if not activity["start_times"]:
        event["visit_minutes"] = duration
    budget.charge(day.number, "Activities", activity["name"], activity)
    return event


def excursions(ref, trip, days, budget, activities):
    first = days[0]
    if ref == "D01":
        first.title = "Arrive in Charikot"
        first.add(
            first.end,
            60,
            "walk",
            "Explore Charikot bazaar",
            "Take an hour to explore the market on foot.",
        )
        if trip.days >= 3:
            days[1].title = "Dolakha Bhimsen Temple"
            visit(days[1], budget, activities, "A05", 10 * 60, walk=90)
    elif ref == "D02":
        first.title = "Arrive in Sauraha"
        if trip.days == 2:
            first.title = "Arrive in Sauraha and go on safari"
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
        first.title = "Arrive in Pokhara"
        visit(first, budget, activities, "A18", 16 * 60)
    elif ref == "D05":
        days[1].title = "Monastic Zone"
        visit(days[1], budget, activities, "A28", 10 * 60, walk=30)
    elif ref == "D07":
        first.title = "Explore Bhaktapur’s old town"
        visit(first, budget, activities, "A35", 10 * 60, return_walk=False)
        visit(first, budget, activities, "A36", first.end, return_walk=False)
        # One of the day's existing meals, with no extra charge.
        last_stop = first.add(
            first.end, 60, "meal", "Have lunch near Dattatreya Square"
        )
        if "food" in trip.interests:
            last_stop = visit(
                first, budget, activities, "A48", first.end, return_walk=False
            )
        last_stop["note"] = (
            "Enjoy the afternoon until it’s time to meet your driver."
            if trip.days == 1
            else "The afternoon is yours. Stay overnight in Bhaktapur."
        )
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
    first.title = "Arrive in " + hub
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
        early = first.end < 14 * 60
        first.add(
            first.end,
            30,
            "stay",
            f"Drop your bags at your hotel in {hub}"
            if early
            else f"Check in at your hotel in {hub}",
            "Ask ahead about storing bags before check-in."
            if early
            else "Allow 30 minutes to walk there and check in.",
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
            "stay" if nights else "walk",
            "Check out and meet your driver"
            if nights
            else "Walk to your agreed pickup spot",
        )
        last.add(
            start,
            90,
            "transport",
            "Take a car back to Kathmandu",
            "Arrange the return ride and fare in advance.",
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
                "Choose your own activities. Set aside extra money for any outings.",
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
