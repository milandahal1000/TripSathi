import re
from urllib.parse import urlsplit

from sqlalchemy import (
    ARRAY,
    CheckConstraint,
    Column,
    Date,
    FetchedValue,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    MetaData,
    Table,
    Text,
    Time,
    case,
    func,
    select,
    tuple_,
)

from itinerary import GAPS, ROUTES, TREK_BUSES

metadata = MetaData()
DESTINATION_ID = r"^D[0-9]{2,9}$"


def valid_source(source):
    try:
        url = urlsplit(source)
        return bool(
            url.scheme in {"http", "https"}
            and url.hostname
            and url.username is None
            and url.port != 0
            and not re.search(r"[\s\\\x00-\x1f\x7f]", source)
        )
    except ValueError:
        return False


def source_columns():
    return (
        Column("source_url", Text, nullable=False),
        Column("checked_on", Date, nullable=False),
    )


destinations = Table(
    "destinations",
    metadata,
    Column("id", Text, primary_key=True, server_default=FetchedValue()),
    Column("name", Text, nullable=False, unique=True),
    Column("district", Text, nullable=False),
    Column("hub", Text, nullable=False),
    Column("tags", ARRAY(Text), nullable=False),
    Column("description", Text, nullable=False),
    Column("access", Text, nullable=False),
    *source_columns(),
    Column("status", Text, nullable=False, server_default="draft"),
    Column("cover", LargeBinary),
    CheckConstraint(
        "status IN ('draft', 'published', 'archived')", name="destination_status"
    ),
)
Index("destination_name_ci", func.lower(func.btrim(destinations.c.name)), unique=True)

nearby_places = Table(
    "nearby_places",
    metadata,
    Column("id", Text, primary_key=True),
    Column("destination_id", ForeignKey("destinations.id"), nullable=False),
    Column("name", Text, nullable=False),
    Column("tags", ARRAY(Text), nullable=False),
    Column("distance", Text),
    Column("travel_or_visit_time", Text),
    Column("access", Text, nullable=False),
    Column("notes", Text, nullable=False),
    *source_columns(),
)

# Each workbook option has a single tariff with the same stable ID.
prices = Table(
    "prices",
    metadata,
    Column("id", Text, primary_key=True),
    Column("destination_id", ForeignKey("destinations.id"), nullable=False),
    Column("low", Integer),
    Column("high", Integer),
    Column("currency", Text, nullable=False),
    Column("charge_unit", Text, nullable=False),
    Column("visitor_category", Text),
    Column("evidence", Text, nullable=False),
    Column("notes", Text, nullable=False),
    *source_columns(),
    CheckConstraint("low >= 0 AND (high IS NULL OR (low IS NOT NULL AND high >= low))"),
    CheckConstraint("(low IS NULL) = (evidence = 'Quote needed')"),
)

simulated_rates = Table(
    "simulated_rates",
    metadata,
    Column("id", ForeignKey("prices.id"), primary_key=True),
    Column("low", Integer, nullable=False),
    Column("high", Integer, nullable=False),
    Column("capacity", Integer),
    Column("confirmed_capacity", Integer),
    CheckConstraint("low >= 0 AND high >= low AND high <= 10000000"),
    CheckConstraint("capacity BETWEEN 1 AND 20"),
    CheckConstraint(
        "(confirmed_capacity BETWEEN 1 AND 20 AND capacity IS NOT NULL) OR confirmed_capacity IS NULL"
    ),
)


def planning_rate(item, fallback):
    """Keep published prices intact. Expose the assumptions used for this unit separately."""
    if not fallback:
        return item
    capacity = fallback["confirmed_capacity"] or item.get("capacity")
    item["capacity"] = capacity
    unit = "Person / visit" if item["id"] in {"A24", "A29"} else item["charge_unit"]
    rate_missing = (
        item["low"] is None or item["high"] is None or item["charge_unit"] != unit
    )
    if rate_missing or (fallback["capacity"] and not capacity):
        rates = fallback if rate_missing else item
        item["simulation"] = {
            "low": rates["low"],
            "high": rates["high"],
            "capacity": capacity or fallback["capacity"],
            "unit": unit,
            "rate_assumed": rate_missing,
            "capacity_assumed": bool(fallback["capacity"] and not capacity),
        }
    return item


activities = Table(
    "activities",
    metadata,
    Column("id", ForeignKey("prices.id"), primary_key=True),
    Column("name", Text, nullable=False),
    Column("tags", ARRAY(Text), nullable=False),
    Column("minutes", Integer),
    Column("start_times", ARRAY(Time)),
    Column("max_group", Integer),
    Column("schedule_notes", Text),
    Column("schedule_checked_on", Date),
    CheckConstraint("max_group > 0"),
    CheckConstraint("minutes > 0"),
)

stays_and_meals = Table(
    "stays_and_meals",
    metadata,
    Column("id", ForeignKey("prices.id"), primary_key=True),
    Column("kind", Text, nullable=False),
    Column("name", Text, nullable=False),
    Column("area", Text, nullable=False),
)

transport = Table(
    "transport",
    metadata,
    Column("id", ForeignKey("prices.id"), primary_key=True),
    Column("route", Text, nullable=False),
    Column("mode", Text, nullable=False),
    Column("travel_time", Text),
    Column("capacity", Integer),
    CheckConstraint("capacity > 0"),
)

route_legs = Table(
    "route_legs",
    metadata,
    Column("transport_id", ForeignKey("transport.id"), primary_key=True),
    Column("position", Integer, primary_key=True),
    Column("origin", Text, nullable=False),
    Column("endpoint", Text, nullable=False),
    Column("departure", Time),
    Column("min_minutes", Integer),
    Column("max_minutes", Integer),
    CheckConstraint("position > 0 AND min_minutes > 0 AND max_minutes >= min_minutes"),
)

nearby_links = Table(
    "nearby_links",
    metadata,
    Column("nearby_id", ForeignKey("nearby_places.id"), primary_key=True),
    Column("option_id", ForeignKey("prices.id"), primary_key=True),
)


# A rolling deploy can run the new planner before the supplementary seed.
# Require both default directions when the template calls for a return service.
def listed_routes():
    pairs = []
    one_way = []
    for ref, (_, outbound, inbound, _, _) in ROUTES.items():
        pairs.append((ref, outbound))
        if inbound:
            pairs.append((ref, inbound))
        else:
            one_way.append(ref)
    owner = prices.c.destination_id
    available = (
        select(owner)
        .join(route_legs, prices.c.id == route_legs.c.transport_id)
        .where(route_legs.c.position == 1, tuple_(owner, prices.c.id).in_(pairs))
        .group_by(owner)
        .having(func.count() == case((owner.in_(one_way), 1), else_=2))
    )
    buses = (
        select(func.count())
        .select_from(route_legs)
        .where(
            route_legs.c.transport_id.in_(TREK_BUSES),
            route_legs.c.position == 1,
            route_legs.c.max_minutes.is_not(None),
        )
        .correlate(None)
        .scalar_subquery()
    )
    return available.where(
        route_legs.c.max_minutes.is_not(None) | prices.c.id.in_(["T11", "T23"]),
        (owner != "D09") | (buses == len(TREK_BUSES)),
    )


# Keep images out of catalog JSON. Only the cover endpoints fetch the bytes.
PUBLIC_FIELDS = (
    destinations.c.id,
    destinations.c.name,
    destinations.c.district,
    destinations.c.hub,
    destinations.c.tags,
    destinations.c.description,
    destinations.c.access,
    destinations.c.source_url,
    destinations.c.checked_on,
    destinations.c.cover.is_not(None).label("has_cover"),
    destinations.c.id.in_(listed_routes()).label("planning_available"),
)
PUBLISHED = destinations.c.status == "published"


def published_destinations():
    return select(*PUBLIC_FIELDS).where(PUBLISHED)


def destination_details(connection, destination_id):
    details = (
        connection.execute(
            published_destinations().where(destinations.c.id == destination_id)
        )
        .mappings()
        .one_or_none()
    )
    if details is None:
        return None

    result = dict(details)
    result["planning_note"] = (
        None if result["planning_available"] else GAPS.get(destination_id)
    )
    result["nearby_places"] = nearby_for(connection, destination_id)
    options = planning_options(connection, [destination_id])[destination_id]
    for table in (activities, transport, stays_and_meals):
        result[table.name] = list(options[table.name].values())
    return result


def nearby_for(connection, destination_id):
    places = connection.execute(
        select(
            nearby_places, func.array_agg(nearby_links.c.option_id).label("related_ids")
        )
        .join(nearby_links)
        .where(nearby_places.c.destination_id == destination_id)
        .group_by(nearby_places.c.id)
        .order_by(nearby_places.c.id)
    ).mappings()
    return [{**place, "related_ids": sorted(place["related_ids"])} for place in places]


def planning_options(connection, ids):
    """Load the same tariffs and ordered legs for one plan or a set of matches."""
    tables = (activities, transport, stays_and_meals)
    result = {ref: {table.name: {} for table in tables} for ref in ids}
    # Ghandruk shares the existing intercity bus fares, including local edits.
    load_ids = set(ids)
    if "D09" in load_ids:
        load_ids.add("D03")
    defaults = {
        row.id: row
        for row in connection.execute(
            select(simulated_rates)
            .join(prices)
            .where(prices.c.destination_id.in_(load_ids))
        ).mappings()
    }
    legs = connection.execute(
        route_legs.select()
        .join(prices, route_legs.c.transport_id == prices.c.id)
        .where(prices.c.destination_id.in_(load_ids))
        .order_by(route_legs.c.transport_id, route_legs.c.position)
    ).mappings()
    by_route = {}
    for leg in legs:
        by_route.setdefault(leg["transport_id"], []).append(dict(leg))

    for table in tables:
        options = connection.execute(
            select(table, *[c for c in prices.c if c.name != "id"])
            .join_from(table, prices)
            .where(prices.c.destination_id.in_(load_ids))
            .order_by(table.c.id)
        ).mappings()
        for row in options:
            item = planning_rate(dict(row), defaults.get(row.id))
            if table is transport:
                item["legs"] = by_route.get(row.id, [])
                if row.id in TREK_BUSES and "D09" in result:
                    result["D09"].setdefault("connections", {})[row.id] = item
            if row.destination_id in result:
                result[row.destination_id][table.name][row.id] = item
    return result
