"""Offer only changes that can be rebuilt from the same trusted catalog."""

from fastapi import HTTPException

from itinerary import PRODUCTS, build_plan
from trips import StopEdit

GAPS = {
    "N04": "The road ends before the trailhead. Confirm the hike and return transfer first.",
    "N07": "The visit duration and transfer to the elephant centre need confirmation.",
    "N10": "Confirm the journey to the pagoda and back before adding it.",
    "N13": "The ticket is listed, but the garden visit duration is missing.",
    "N20": "The road transfer and visit duration need confirmation.",
}
INCLUDED = {"N09": "A18", "N14": "A28", "N17": "A35", "N18": "A36", "N19": "A37"}


def calculate(trip, options):
    return build_plan(
        trip,
        trip.destination_id,
        options,
        car=trip.outbound == "private_car",
        entry_id=trip.entry_id,
        stops=trip.stops,
        early_buses=trip.early_buses,
    )


def missing(plan):
    return [
        line["name"] for c in plan["charges"] for line in c["lines"] if line["reason"]
    ]


def preview(trip, options, current, place):
    ref = place["id"]
    row = {
        "id": ref,
        "name": place["name"],
        "access": place["access"],
        "tickets": [],
        "choices": [],
    }
    product = PRODUCTS.get(ref, INCLUDED.get(ref))
    used = {line["id"] for c in current["charges"] for line in c["lines"]}
    if (
        ref == "N02"
        and "T05" in used
        and not any(s.place_id == ref for s in trip.stops)
    ):
        return {
            **row,
            "reason": "Kuri is already planned. Remove that outing first to include the cable car.",
        }
    if product and product in used:
        return {**row, "reason": "Already in your itinerary."}
    if ref not in PRODUCTS or product not in place["related_ids"]:
        return {
            **row,
            "reason": GAPS.get(ref, "The route or visit time needs confirmation."),
        }
    if ref == "N02":
        row["tickets"] = [
            {"id": key, "name": item["visitor_category"], "price": item["low"]}
            for key in ("A01", "A02", "A03")
            if key in place["related_ids"]
            and (item := options["activities"].get(key))
            and item["charge_unit"] == "Person / return"
            and item["visitor_category"]
        ]
        row["access"] = "4WD to Kuri Bazaar, then a return cable car ride"
        if not row["tickets"]:
            return {
                **row,
                "reason": "Confirm the cable car service and ticket categories.",
            }
    for action in ("fit", "replace", "extend"):
        if action == "replace" and (trip.days < 3 or trip.stops):
            row["reason"] = (
                "There’s no sightseeing day you can replace without removing other stops."
            )
            continue
        if action == "extend" and trip.days == 30:
            row["reason"] = "Trips can have up to 30 days."
            continue
        for ticket in [None, *row["tickets"]]:
            edit = StopEdit(
                place_id=ref, action=action, ticket_id=ticket["id"] if ticket else None
            )
            days = trip.days + int(action == "extend")
            revised = calculate(
                trip.model_copy(update={"days": days, "stops": [*trip.stops, edit]}),
                options,
            )
            summary = revised["summary"]
            if not revised["days"]:
                row["reason"] = summary["reason"]
                continue
            change = revised["changes"][-1]
            day = change["day"]
            row["choices"].append(
                {
                    "edit": edit.model_dump(),
                    "days": days,
                    "day": revised["days"][day - 1],
                    "start": change["start"],
                    "end": change["end"],
                    "replaces": current["days"][day - 1]["title"]
                    if action == "replace"
                    else None,
                    "summary": summary,
                    "missing": missing(revised),
                    "delta": {
                        k: summary[k] - current["summary"][k]
                        if summary[k] is not None and current["summary"][k] is not None
                        else None
                        for k in ("low", "high")
                    },
                }
            )
        if action == "fit" and row["choices"]:
            break
    if any(c["edit"]["action"] == "replace" for c in row["choices"]):
        row["reason"] = (
            "Both visits won’t fit on day 2. Replace the planned visit or return a day later."
        )
    return row


def replay(trip, options, places, *, omit=None):
    # Start from the original length, including when the removed outing added a day.
    original = trip.days - sum(s.action == "extend" for s in trip.stops)
    if original < 1:
        raise HTTPException(
            422, "Allow enough time for the original trip and each extra day."
        )
    request = trip.model_copy(update={"days": original, "stops": []})
    plan = calculate(request, options)
    for stop in trip.stops:
        if stop.place_id == omit:
            continue
        place = next((p for p in places if p["id"] == stop.place_id), None)
        choices = (
            preview(request, options, plan, place)["choices"]
            if place and plan["days"]
            else []
        )
        choice = next((c for c in choices if c["edit"] == stop.model_dump()), None)
        if not choice and omit:
            # Removing a replacement can restore a visit that was added back later.
            if any(
                line["id"] == PRODUCTS[stop.place_id]
                for category in plan["charges"]
                for line in category["lines"]
            ):
                continue
            # Reuse a newly free slot or keep an extra day for a dependent visit.
            # Never replace another activity or change a ticket automatically.
            choice = next(
                (
                    c
                    for c in choices
                    if c["edit"]["action"] != "replace"
                    and c["edit"]["ticket_id"] == stop.ticket_id
                ),
                None,
            )
            if not choice:
                return None
            stop = StopEdit(**choice["edit"])
        if not choice:
            raise HTTPException(
                422, "This change no longer fits. Review the route and nearby stops."
            )
        request = request.model_copy(
            update={"days": choice["days"], "stops": [*request.stops, stop]}
        )
        plan = calculate(request, options)
    return request, plan


def revised_plan(trip, options, places):
    # Only preview removals after validating the exact edits the traveler submitted.
    _, plan = replay(trip, options, places)
    if plan["days"]:
        plan["nearby"] = [preview(trip, options, plan, p) for p in places]
        plan["nearby"].sort(key=lambda p: (not p["choices"], p["id"] != "N02"))
        added = {s.place_id for s in trip.stops}
        for place in plan["nearby"]:
            if place["id"] not in added:
                continue
            remaining = replay(trip, options, places, omit=place["id"])
            if remaining:
                request, revised = remaining
                place["without"] = {
                    "days": request.days,
                    "stops": [s.model_dump() for s in request.stops],
                    "summary": revised["summary"],
                }
    return plan


def budget_help(trip, plan, options, destinations):
    """Preserve the stay, visits and party size. Compare the whole range, not just its low end."""
    current = plan["summary"]
    if current["high"] is None or current["high"] <= trip.budget_npr:
        return None
    result = {"cheaper": None, "alternatives": []}
    if trip.destination_id == "D02" and not trip.early_buses:
        request = trip.model_copy(update={"early_buses": True, "outbound": "default"})
        cheaper = calculate(request, options["D02"])
        cost = cheaper["summary"]
        if (
            cheaper["days"]
            and missing(cheaper) == missing(plan)
            and cost["high"] is not None
            and cost["high"] < current["high"]
            and cost["low"] < current["low"]
        ):
            result["cheaper"] = {
                "summary": cost,
                "saving": current["high"] - cost["high"],
                "out": cheaper["days"][0]["events"][0]["start"],
                "back": cheaper["days"][-1]["events"][-1]["start"],
            }
            if cost["status"] == "within":
                return result
    for place in destinations:
        ref = place["id"]
        if ref == trip.destination_id or ref not in options:
            continue
        for early in [False, True] if ref == "D02" else [False]:
            alternative = build_plan(trip, ref, options[ref], early_buses=early)
            if alternative["summary"]["status"] == "within" and not alternative[
                "summary"
            ].get("simulated"):
                result["alternatives"].append(
                    {
                        "id": ref,
                        "name": place["name"],
                        "early_buses": early,
                        "summary": alternative["summary"],
                        "shared": sorted(
                            set(place["tags"]).intersection(trip.interests)
                        ),
                    }
                )
                break
    result["alternatives"].sort(
        key=lambda p: (-len(p["shared"]), p["summary"]["high"], p["id"])
    )
    return result
