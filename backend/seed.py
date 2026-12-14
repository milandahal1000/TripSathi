"""Validate a complete workbook snapshot before inserting any catalog records."""

import argparse
import json
import re
from datetime import date, time
from urllib.parse import urlsplit

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from catalog import metadata, nearby_links, nearby_places, prices
from database import database_engine
from routes import legs
from workbook import SHEETS, SNAPSHOT, read_workbook

# Rechecked on the same operator pages as the source rates, separately from prices.
SCHEDULES = {
    "A14": (["06:30", "13:30"], 7, "Shared jeep, approximately 3–4 hours."),
    "A15": (
        ["06:30"],
        8,
        "Reserve a full day. Return around sunset, exact time unknown.",
    ),
    "A16": (["06:30"], 7, "Eight-hour shared jeep tour."),
}
PREFIXES = {
    "Destinations": "D",
    "Nearby Places": "N",
    "Transport": "T",
    "Activities": "A",
    "Stays and Meals": "HM",
}


def tags(value):
    return [tag.strip().lower() for tag in value.split(",")]


def related_ids(value):
    for part in value.split(","):
        match = re.fullmatch(r"([AT])(\d{2})(?:[–-]\1(\d{2}))?", part.strip())
        if not match:
            raise ValueError(f"Invalid related ID {part}")
        prefix, first, last = match.groups()
        if last and last < first:
            raise ValueError(f"Reversed related IDs {part}")
        for number in range(int(first), int(last or first) + 1):
            yield f"{prefix}{number:02}"


def validate_row(sheet, row):
    ref = row[0]
    if not re.fullmatch(f"[{PREFIXES[sheet]}][0-9]{{2}}", str(ref)):
        raise ValueError(f"Invalid ID {ref} in {sheet}")
    for field, value in zip(SHEETS[sheet].split("|"), row, strict=True):
        if field in {"Minutes", "Low / from NPR", "High NPR"}:
            if value is not None and (
                type(value) is not int
                or value < 0
                or (field == "Minutes" and value == 0)
            ):
                raise ValueError(f"{ref} has invalid {field}")
        elif value is None and field in {
            "Travel time",
            "Distance / endpoint",
            "Travel or visit time",
        }:
            continue
        elif not isinstance(value, str) or not value.strip() or value.startswith("="):
            raise ValueError(f"{ref} has invalid {field}")
    source = row[-1]
    try:
        url = urlsplit(source)
        valid = (
            url.scheme in {"http", "https"}
            and url.hostname
            and url.username is None
            and url.port != 0
            and not re.search(r"[\s\\\x00-\x1f\x7f]", source)
        )
    except ValueError:
        valid = False
    if not valid:
        raise ValueError(f"{ref} has an invalid source URL")


def catalog_rows(data):
    checked = date.fromisoformat(data["checked_on"])
    result = {name: [] for name in metadata.tables}
    bases = {}
    owners = {}
    for sheet in SHEETS:
        if not data[sheet]:
            raise ValueError(f"Empty sheet {sheet}")
        for row in data[sheet]:
            validate_row(sheet, row)
            ref, base, *values, url = row
            if ref in owners:
                raise ValueError(f"Duplicate ID {ref}")
            source = {"id": ref, "source_url": url, "checked_on": checked}
            if sheet == "Destinations":
                if base in bases:
                    raise ValueError(f"Duplicate base {base}")
                bases[base] = ref
                district, hub, interests, description, access = values
                result["destinations"].append(
                    dict(
                        **source,
                        name=base,
                        district=district,
                        hub=hub,
                        tags=tags(interests),
                        description=description,
                        access=access,
                    )
                )
                owners[ref] = ref
                continue
            if base not in bases:
                raise ValueError(f"{ref} has unknown base {base}")
            owners[ref] = bases[base]
            source["destination_id"] = bases[base]
            if sheet == "Nearby Places":
                name, interests, distance, timing, access, links, notes = values
                result["nearby_places"].append(
                    dict(
                        **source,
                        name=name,
                        tags=tags(interests),
                        distance=distance,
                        travel_or_visit_time=timing,
                        access=access,
                        notes=notes,
                    )
                )
                options = list(related_ids(links))
                if len(options) != len(set(options)):
                    raise ValueError(f"{ref} has duplicate links")
                result["nearby_links"].extend(
                    {"nearby_id": ref, "option_id": key} for key in options
                )
                continue

            visitor = None
            if sheet == "Transport":
                route, mode, low, high, unit, timing, evidence, notes = values
                result["transport"].append(
                    {
                        "id": ref,
                        "route": route,
                        "mode": mode,
                        "travel_time": timing,
                        "capacity": 4 if ref == "T11" else None,
                    }
                )
                result["route_legs"].extend(legs(ref, route, timing, notes))
            elif sheet == "Activities":
                name, interests, visitor, low, high, unit, minutes, evidence, notes = (
                    values
                )
                starts, capacity, schedule = SCHEDULES.get(ref, ([], None, None))
                result["activities"].append(
                    {
                        "id": ref,
                        "name": name,
                        "tags": tags(interests),
                        "minutes": minutes,
                        "start_times": [time.fromisoformat(v) for v in starts] or None,
                        "max_group": capacity,
                        "schedule_notes": schedule,
                        "schedule_checked_on": date(2026, 12, 14) if schedule else None,
                    }
                )
            else:
                kind, name, area, low, high, unit, evidence, notes = values
                result["stays_and_meals"].append(
                    {"id": ref, "kind": kind, "name": name, "area": area}
                )
            if (low is None) != (evidence == "Quote needed") or (
                high is not None and (low is None or high < low)
            ):
                raise ValueError(f"{ref} has inconsistent prices or evidence")
            result["prices"].append(
                dict(
                    **source,
                    low=low,
                    high=high,
                    currency="NPR",
                    charge_unit=unit,
                    visitor_category=visitor,
                    evidence=evidence,
                    notes=notes,
                )
            )

    if len(bases) != 10:
        raise ValueError("Expected all 10 destination profiles")
    for link in result["nearby_links"]:
        place, option = link["nearby_id"], link["option_id"]
        if owners.get(option) != owners[place]:
            raise ValueError(f"{place} has missing or cross-destination link {option}")
    return result


def seed(connection, rows):
    for table in metadata.sorted_tables:
        # Existing rows may contain local quotes or corrections. Never overwrite them.
        statement = insert(table).on_conflict_do_nothing(
            index_elements=table.primary_key.columns
        )
        connection.execute(statement, rows[table.name])

    # A previously edited base must not silently connect two different destinations.
    mismatch = (
        select(nearby_links.c.nearby_id)
        .select_from(nearby_links.join(nearby_places).join(prices))
        .where(nearby_places.c.destination_id != prices.c.destination_id)
    )
    if place := connection.scalar(mismatch):
        raise ValueError(f"{place} conflicts with an existing destination link")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--workbook", help="Read an original .xlsx instead of the catalog snapshot"
    )
    args = parser.parse_args()
    data = (
        read_workbook(args.workbook)
        if args.workbook
        else json.loads(SNAPSHOT.read_text())
    )
    rows = catalog_rows(data)
    with database_engine(admin=True).begin() as connection:
        seed(connection, rows)
    print("Validated", {name: len(items) for name, items in rows.items()})
