from sqlalchemy import select

from catalog import activities, destinations, prices, published_destinations
from itinerary import VISITS

WEIGHTS = {
    "semantic": 40,
    "interests": 20,
    "budget": 15,
    "activities": 10,
    "duration": 10,
    "completeness": 5,
}


def catalog_profiles(connection, available_ids=None):
    query = published_destinations().order_by(destinations.c.id)
    if available_ids is not None:
        query = query.where(destinations.c.id.in_(available_ids))
    profiles = {
        row.id: dict(row, activities={}) for row in connection.execute(query).mappings()
    }
    options = (
        select(prices.c.destination_id, activities.c.name, activities.c.tags)
        .join_from(activities, prices)
        .where(prices.c.destination_id.in_(profiles))
        .order_by(activities.c.id)
    )
    for ref, name, tags in connection.execute(options):
        # Several visitor tariffs can describe the same activity.
        profiles[ref]["activities"].setdefault(name, set()).update(tags)
    return profiles


def destination_text(place):
    return (
        f"{place['name']}. {place['description']} "
        f"Interests: {', '.join(place['tags'])}. "
        f"Activities: {'; '.join(place['activities'])}."
    )


def rank(trip, profiles, model):
    interests = set(trip.interests)
    if model:
        text = f"Interests: {', '.join(sorted(interests))}. {trip.preferences.strip()}"
        query = model.encode(text.strip())

    rows = []
    for ref, place in profiles.items():
        tags = sorted(interests.intersection(place["tags"]))
        options = place["activities"]
        examples = []
        remaining = interests.copy()
        for name, activity_tags in options.items():
            if remaining & activity_tags:
                examples.append(name)
                remaining -= activity_tags
        score = None
        if model:
            # Both vectors are unit length, so the dot product is cosine similarity.
            score = float(model.destination(destination_text(place)) @ query)
        rows.append(
            {
                "id": ref,
                "name": place["name"],
                "matched_interests": tags,
                "examples": examples[:2],
                "description": place["description"],
                "overlap": len(tags),
                "cosine": score,
            }
        )

    def ordered(key):
        return sorted(rows, key=lambda row: (-row[key], row["id"]))

    return {
        "semantic": ordered("cosine") if model else None,
        "baseline": ordered("overlap"),
    }


def budget_fit(summary, limit):
    if summary.get("simulated"):
        if summary["unresolved"]:
            return 0.125 if summary["high"] <= limit else 0
        if summary["high"] <= limit:
            return 0.5
        return 0.25 if summary["low"] <= limit else 0
    if summary["status"] == "incomplete":
        high = summary["high"]
        return 0.25 if high is not None and high <= limit else 0
    return {"within": 1, "range": 0.5, "over": 0}[summary["status"]]


def hybrid_rank(trip, matches, plans, options):
    """Score the exact default schedule behind each card, reusing the two rankers."""
    interests = set(trip.interests)
    ranked = []
    for match in matches:
        ref = match["id"]
        plan = plans.get(ref)
        if not plan or not plan["days"]:
            continue
        summary = plan["summary"]
        lines = [line for group in plan["charges"] for line in group["lines"]]
        # Walking stages can be covered by a guide charge rather than tickets.
        covered = set()
        visits = []
        keys = [line["id"] for line in lines]
        keys.extend(
            event["visit_id"]
            for day in plan["days"]
            for event in day["events"]
            if "visit_id" in event
        )
        for key in dict.fromkeys(keys):
            if key in VISITS:
                tags = interests.intersection(options[ref]["activities"][key]["tags"])
                if tags:
                    covered.update(tags)
                    visits.append(VISITS[key])

        cosine = match["cosine"]
        if cosine is None and not (match["overlap"] or covered):
            continue
        scheduled = sum(
            any(event["kind"] != "free" for event in day["events"])
            for day in plan["days"]
        )
        components = {
            "semantic": None if cosine is None else max(0, min(1, cosine)),
            "interests": match["overlap"] / len(interests),
            "budget": budget_fit(summary, trip.budget_npr),
            "activities": len(covered) / len(interests),
            "duration": scheduled / trip.days,
            "completeness": sum(
                0.5 if "simulation" in line else 1
                for line in lines
                if line["low"] is not None
            )
            / len(lines)
            if lines
            else 0,
        }
        # Exclude only unavailable signals. A genuine zero keeps its weight.
        weights = {k: w for k, w in WEIGHTS.items() if components[k] is not None}
        score = sum(w * components[k] for k, w in weights.items()) / sum(
            weights.values()
        )
        ranked.append(
            {
                **match,
                "examples": visits[:2],
                "score": score,
                "components": components,
                "scheduled_activities": visits,
                "activity_interests": sorted(covered),
                "scheduled_days": scheduled,
                "budget_status": summary["status"],
                "missing_categories": [
                    g["name"] for g in plan["charges"] if g["incomplete"]
                ],
            }
        )
    return sorted(ranked, key=lambda row: (-row["score"], row["id"]))
