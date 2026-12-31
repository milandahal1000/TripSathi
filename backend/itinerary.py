"""Day plans in Nepal local time. Stable workbook IDs select compatible options."""

from math import ceil

from costs import ROOM_SIZE, Budget
from routes import GHANDRUK, GHODATABELA, LANGTANG, PERMITS, TIMING_SOURCES

# For multi-stage trips the IDs identify the private transfer pair.
TREK_BUSES = ("T15", "T16")
ROUTES = {
    "D01": ("Charikot", "T01", "T02", "H09", "M03"),
    "D02": ("Sauraha", "T07", "T08", "H10", "M02"),
    "D03": ("Pokhara", "T15", "T16", None, "M04"),
    "D04": ("Bandipur Bazaar", "T30", "T31", "H25", "M05"),
    "D05": ("Lumbini", "T19", "T20", None, None),
    "D06": ("Nagarkot", "T32", "T33", "H26", "M06"),
    "D07": ("Bhaktapur", "T23", None, None, None),
    "D08": ("Janakpur", "T24", "T25", None, None),
    "D09": ("Ghandruk village", "T34", "T35", "H27", "M07"),
    "D10": ("Syabrubesi", "T36", "T37", "H28", "M08"),
}

# Only these excursions need a separate visitor tariff. Safari packages include entry.
ENTRY = {
    "D05": ("Lumbini site entry", ("A25", "A26", "A27")),
    "D07": ("Old town admission", ("A33", "A34")),
    "D09": ("Annapurna Conservation Area entry", ("A49", "A50", "A42")),
    "D10": ("Langtang National Park entry", ("A43", "A44", "A45")),
}

# A nearby record can link several products. Check the specific one used by each outing.
PRODUCTS = {
    "N01": "T05",
    "N02": "T05",
    "N03": "A05",
    "N05": "A11",
    "N06": "A10",
    "N08": "A16",
}

VISITS = {
    "A05": "Visit Dolakha Bhimsen Temple",
    "A10": "Stroll along the Rapti riverfront",
    "A11": "Visit the Tharu Cultural Museum",
    "A14": "Meet your guide for a shared jeep safari",
    "A15": "Meet your guide for canoeing and a jungle safari",
    "A16": "Take a full-day jeep safari to the Gharial Breeding Centre",
    "A18": "Explore Phewa Lake",
    "A24": "Walk through Bandipur Bazaar and Tundikhel",
    "A28": "Visit the monasteries in Lumbini",
    "A29": "Visit the Himalayan viewpoint in Nagarkot",
    "A35": "Walk to Nyatapola Temple in Taumadhi Square",
    "A36": "Continue to Dattatreya Square",
    "A37": "Visit Janaki Mandir",
    "A40": "Walk from Kimche to Ghandruk village",
    "A46": "Trek from Ghodatabela to Langtang village",
    "A47": "Trek from Langtang village to Kyanjin Gompa",
    "A48": "Try Juju Dhau, Bhaktapur’s sweet yogurt",
}

GAPS = {
    "D09": "The Pokhara–Ghandruk transfer, final walk and return leg need times and quotes. A trek to Landruk needs separate walking stages.",
    "D10": "The road ends at Syabrubesi. Confirm the trek stages to Langtang village and Kyanjin Gompa, rest days, guide, permits, overnight stops and return stages.",
}


class ScheduleGap(Exception):
    """A required time or connection cannot be supported by this catalog."""

    def __init__(self, message, *, minimum_days=None):
        super().__init__(message)
        self.minimum_days = minimum_days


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
        transfer = service["mode"] == "Private transfer"
        car = service["id"] in {"T11", "T23"} or transfer
        if transfer:
            vehicle = "a private vehicle"
            note = "Estimated drive with flexible pickup. Confirm the time, vehicle capacity and fare with the driver."
        elif car:
            vehicle = "a car"
            note = "Confirm the pickup time and fare with your driver."
        else:
            vehicle = "the minibus" if service["id"] in {"T24", "T25"} else "the bus"
            note = service["mode"] + "."
            if not leg["departure"]:
                note += " Check the departure time before you go."
        if returning and not day.events:
            day.add(
                start - 30,
                30,
                "stay",
                "Check out and meet your driver"
                if car
                else "Check out and head to the bus stop",
                "Allow 30 minutes to get there from your hotel.",
            )
        event = day.add(
            start,
            duration,
            "transport",
            f"Take {vehicle} from {origin} to {leg['endpoint']}",
            note,
        )
        if transfer:
            event["source_url"] = TIMING_SOURCES[service["id"]]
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
    elif ref in {"A14", "A15", "A16"}:
        raise ScheduleGap("Confirm the safari departure before planning this day.")
    duration = activity["minutes"]
    full_day = ref == "A15" and duration is None
    if not duration and not full_day:
        raise ScheduleGap(f"Confirm the duration for {activity['name']}.")
    notes = []
    if ref in {"A14", "A15", "A16"}:
        notes.append("Ask your guide where to meet. Park entry is included.")
        limit = activity["max_group"]
        if not limit or budget.trip.party_size > limit:
            raise ScheduleGap(
                f"{activity['name']} needs a confirmed group departure. Check capacity or split the party before booking."
            )
    if full_day:
        notes.append("Expect to finish around sunset. Check whether lunch is included.")
    if ref == "A16":
        notes.append("Your guide provides a packed lunch.")
    if ref == "A18":
        notes.append(
            "If you want a boat ride, ask about the fare and trip length first."
        )
    if ref == "A29":
        notes.append("This is a daytime visit. Mountain views depend on the weather.")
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
    name = activity["name"]
    if ref in {"A24", "A29"} and activity.get("simulation", {}).get("rate_assumed"):
        name = VISITS[ref] + " · incidentals"
    budget.charge(day.number, "Activities", name, activity)
    return event


def excursions(ref, trip, days, budget, activities, replace):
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
        if trip.days >= 3 and not replace:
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
            if culture_only and not replace:
                days[1].title = "Tharu culture"
                visit(days[1], budget, activities, "A11", 10 * 60)
            elif not replace:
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
    elif ref == "D04":
        first.title = "Explore Bandipur Bazaar"
        visit(first, budget, activities, "A24", 15 * 60)
    elif ref == "D05":
        days[1].title = "Monastic Zone"
        visit(days[1], budget, activities, "A28", 10 * 60, walk=30)
    elif ref == "D06":
        first.title = "Nagarkot viewpoint"
        visit(first, budget, activities, "A29", 10 * 60)
        if trip.days == 1:
            first.add(
                max(first.end, 12 * 60), 60, "meal", "Lunch before the drive back"
            )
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


def kuri_trip(day, budget, options, stop):
    service = options["transport"].get("T05")
    legs = service.get("legs", []) if service else []
    if [(leg["origin"], leg["endpoint"]) for leg in legs] != [
        ("Charikot", "Kuri Bazaar"),
        ("Kuri Bazaar", "Charikot"),
    ] or any(not leg["max_minutes"] for leg in legs):
        raise ScheduleGap("Confirm both 4WD travel times between Charikot and Kuri.")
    day.title = "Kuri Bazaar"
    day.add(
        8 * 60,
        legs[0]["max_minutes"],
        "transport",
        "Take a 4WD from Charikot to Kuri Bazaar",
        "Arrange a driver for both directions and agree on the fare first.",
    )
    budget.charge(
        day.number, "Transport", "Return 4WD between Charikot and Kuri", service
    )
    if stop.place_id == "N02":
        day.title = "Kalinchowk Bhagwati Temple"
        ticket = options["activities"].get(stop.ticket_id)
        ride = options["activities"].get(stop.ticket_id or "A01")
        if not ride or not ride["minutes"]:
            raise ScheduleGap("Confirm the return cable car ride time.")
        # The tariff covers both rides. Allow 30 minutes for queues and an hour at the temple.
        day.add(
            day.end,
            30 + ride["minutes"] + 60,
            "activity",
            "Ride the cable car up, visit the temple and ride back",
            "Buy a return ticket at Kuri. Allow 30 minutes for queues and an hour at the temple.",
        )
        if day.end > 16 * 60:
            raise ScheduleGap(
                "The return ride would miss the 4 PM cable car closing time."
            )
        budget.charge(
            day.number,
            "Activities",
            "Return cable car" + (" · " + ticket["visitor_category"] if ticket else ""),
            ticket,
            reason=None if ticket else "Check ticket prices for each traveler at Kuri.",
        )
        budget.charge(
            day.number,
            "Activities",
            "Temple access",
            reason="Check whether a local fee applies.",
        )
    day.add(day.end, 60, "meal", "Explore Kuri Bazaar and stop for lunch")
    day.add(
        day.end,
        legs[1]["max_minutes"],
        "transport",
        "Ride back to Charikot with your driver",
    )


def add_stops(days, base_days, budget, options, stops, meal_counts):
    changes = []
    # An extension inserts a day before the return, keeping the original arrival and excursions.
    return_index = base_days - 1
    for stop in stops:
        ref = stop.place_id
        activity = PRODUCTS[ref]
        if any(line["id"] == activity for line in budget.lines):
            raise ScheduleGap("This stop is already part of your route.")
        if stop.action == "extend":
            day = days[return_index]
            return_index += 1
        elif stop.action == "replace":
            day = days[1]
        else:
            day = next((d for d in days[1:return_index] if not d.events), None)
            if day is None and ref in {"N05", "N06"}:
                # Short walks can also follow an existing outing, with a daytime return.
                duration = options["activities"].get(activity, {}).get("minutes")
                if duration:
                    day = next(
                        (
                            d
                            for d in days[:return_index]
                            if d.end + 30 + duration <= 17 * 60
                        ),
                        None,
                    )
            if day is None:
                raise ScheduleGap(
                    "There isn’t enough time between your existing stops."
                )
        start_index = len(day.events)
        if activity == "T05":
            kuri_trip(day, budget, options, stop)
        else:
            title = {
                "N03": "Dolakha Bhimsen Temple",
                "N05": "Tharu Cultural Museum",
                "N06": "Rapti riverfront",
                "N08": "Gharial Breeding Centre",
            }[ref]
            day.title = day.title + " & " + title if day.events else title
            visit(
                day,
                budget,
                options["activities"],
                activity,
                6 * 60 if ref == "N08" else 10 * 60,
                walk=90 if ref == "N03" else 15,
            )
            if ref == "N08":
                meal_counts[day.number - 1] -= 1
        first = day.events[start_index]
        changes.append(
            {
                "place_id": ref,
                "day": day.number,
                "start": first.get("leave_at", first["start"]),
                "end": clock(day.end),
            }
        )
    return changes


def trek_schedule(ref, days, budget, options):
    """Fixed walking stages. Extra days stay at the lower return base."""
    services = options["transport"]
    ghandruk = ref == "D09"
    minimum = 4 if ghandruk else 11
    if len(days) < minimum:
        raise ScheduleGap(
            f"Allow at least {minimum} days for the complete route, overnight stops and return to Kathmandu.",
            minimum_days=minimum,
        )

    def stage(number, title, start, duration, source, key=None, note=""):
        day = days[number - 1]
        day.title = title
        if key and key not in options["activities"]:
            raise ScheduleGap(f"The walking stage for {title} needs confirmation.")
        event = day.add(
            start,
            duration,
            "activity",
            VISITS[key] if key else title,
            note or "Estimated walking time. Check the trail and pace with your guide.",
        )
        event["source_url"] = source
        if key:
            event["visit_id"] = key

    if ghandruk:
        buses = options.get("connections", services)
        days[0].title = "Overnight in Pokhara"
        travel(days[0], budget, buses.get("T15"), "Kathmandu", "Pokhara")
        travel(days[1], budget, services.get("T34"), "Pokhara", "Kimche")
        stage(2, "Overnight in Ghandruk", 630, 120, GHANDRUK, "A40")
        stage(3, "Walk back to Kimche", 480, 90, GHANDRUK)
        travel(days[2], budget, services.get("T35"), "Kimche", "Pokhara")
        days[2].title = "Return to Pokhara"
        days[-1].title = "Return to Kathmandu"
        travel(
            days[-1], budget, buses.get("T16"), "Pokhara", "Kathmandu", returning=True
        )
        guide, count, extra_base = "M09", 2, "Pokhara"
    else:
        days[0].title = "Overnight in Syabrubesi"
        travel(days[0], budget, services.get("T36"), "Kathmandu", "Syabrubesi")
        stage(2, "Trek to Lama Hotel", 480, 360, LANGTANG)
        stage(3, "Trek to Ghodatabela", 480, 360, GHODATABELA)
        days[3].title = "Acclimatization in Ghodatabela"
        stage(5, "Overnight in Langtang village", 480, 300, GHODATABELA, "A46")
        stage(6, "Overnight in Kyanjin Gompa", 480, 300, LANGTANG, "A47")
        days[6].title = "Acclimatization in Kyanjin Gompa"
        for day in (days[3], days[6]):
            day.add(
                480,
                480,
                "stay",
                day.title,
                "Rest day. Confirm altitude, lodging and the onward route with your licensed guide.",
            )
        stage(8, "Descend to Lama Hotel", 450, 480, GHODATABELA)
        stage(9, "Walk back to Syabrubesi", 480, 360, LANGTANG)
        days[9].title = "Return to Kathmandu"
        travel(
            days[9],
            budget,
            services.get("T37"),
            "Syabrubesi",
            "Kathmandu",
            returning=True,
        )
        days[10].title = "Return buffer in Kathmandu"
        days[10].add(
            480,
            480,
            "free",
            days[10].title,
            "Keep this day open for road or weather delays.",
        )
        guide, count, extra_base = "M10", 8, "Kathmandu"
    budget.charge(
        2,
        "Activities",
        f"Licensed guide · {count} days per traveler",
        options["stays_and_meals"].get(guide),
        counts=[1] * count,
        reason=None
        if guide in options["stays_and_meals"]
        else "Confirm the daily guide rate.",
    )
    return extra_base


def schedule(trip, ref, options, car, entry_id, stops, early_buses):
    base_days = trip.days - sum(stop.action == "extend" for stop in stops)
    replace = any(stop.action == "replace" for stop in stops)
    if base_days < 1 or (
        replace
        and (
            base_days < 3
            or stops[0].action != "replace"
            or sum(s.action == "replace" for s in stops) > 1
        )
    ):
        raise ScheduleGap("There is no full sightseeing day to replace.")
    original = trip.model_copy(update={"days": base_days})
    if ref not in ROUTES:
        raise ScheduleGap(GAPS.get(ref, "Route times and prices need confirmation."))
    hub, outbound, inbound, room, meal = ROUTES[ref]
    if ref == "D02":
        if early_buses:
            outbound, inbound = "T09", "T10"
        elif car:
            outbound = "T11"
        elif base_days == 2:
            outbound = "T09"
    services = options["transport"]
    stays = options["stays_and_meals"]
    days = [Day(i + 1) for i in range(trip.days)]
    first, last = days[0], days[-1]
    budget = Budget(trip)
    first.title = "Arrive in " + hub
    trekking = ref in {"D09", "D10"}
    if trekking:
        if stops:
            raise ScheduleGap("Nearby stops cannot replace a trekking stage.")
        hub = trek_schedule(ref, days, budget, options)
    else:
        travel(first, budget, services.get(outbound), "Kathmandu", hub)
    if ref == "D05" and trip.days < 3:
        raise ScheduleGap(
            "Allow at least three days for both long bus journeys and a visit to Lumbini.",
            minimum_days=3,
        )
    if inbound and base_days == 1 and ref != "D06":
        raise ScheduleGap(
            f"The round trip to {hub} leaves no usable visit on the listed services. Choose at least two days.",
            minimum_days=2,
        )
    nights = trip.days - 1
    if nights:
        lodging = stays.get(room)
        capacity = (
            ROOM_SIZE
            if room in {"H09", "H10"}
            else (
                (lodging.get("simulation") or lodging).get("capacity")
                if lodging
                else None
            )
        )
        rooms = ceil(trip.party_size / capacity) if capacity else None
        early = first.end < 14 * 60
        if not trekking:
            last.title = "Return to Kathmandu"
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
    meal_counts = [1] if not nights else [2] + [3] * (trip.days - 2) + [2]
    excursions(ref, original, days, budget, options["activities"], replace)
    changes = add_stops(days, base_days, budget, options, stops, meal_counts)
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
            2 if ref in {"D05", "D09"} else 1,
            "Activities",
            name,
            admission,
            reason=None
            if admission
            else "Confirm the admission rate for each eligible visitor.",
        )
    if trekking:
        # The NTB lists Langtang and specific Annapurna routes. Do not infer
        # eligibility or exemptions for a mixed party or the short Kimche walk.
        tims_id = {"A44": "A51", "A45": "A52"}.get(entry_id)
        tims = options["activities"].get(tims_id)
        budget.charge(
            1,
            "Activities",
            "TIMS card",
            tims,
            reason=None
            if tims
            else "Confirm TIMS requirements and applicable fees with the trekking agency.",
        )
        event = first.events[0]
        event["note"] += (
            " Arrange a licensed guide and TIMS card through a registered agency before the Langtang trek."
            if ref == "D10"
            else "Arrange a licensed guide and confirm conservation entry and TIMS requirements before the walk."
        )
        event["permit_url"] = PERMITS + "tims-card"
    elif inbound:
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
        "changes": changes,
        "days": [
            {"day": d.number, "title": d.title, "events": d.events, **cost}
            for d, cost in zip(days, budget.daily, strict=True)
        ],
        "charges": budget.categories(),
        "entry_options": entry_options,
        "car": car,
        "can_switch": ref == "D02" and "T11" in services,
    }


def build_plan(
    trip, ref, options, *, car=False, entry_id=None, stops=(), early_buses=False
):
    try:
        return schedule(trip, ref, options, car, entry_id, stops, early_buses)
    except ScheduleGap as error:
        return {
            "summary": {
                "status": "unavailable",
                "reason": str(error),
                **({"minimum_days": error.minimum_days} if error.minimum_days else {}),
                "low": None,
                "high": None,
            },
            "days": [],
            "charges": [],
            "entry_options": [],
            "car": car,
            "can_switch": False,
        }
