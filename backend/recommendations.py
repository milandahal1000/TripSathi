from sqlalchemy import select

from catalog import activities, destinations, prices, published_destinations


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
