"""Resolve Nepal settlement and active catalog names to planner starting points."""

import csv
from functools import lru_cache
from itertools import chain
from pathlib import Path
from typing import NamedTuple

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Destination
from app.schemas.itineraries import StartingPlace


class Entry(NamedTuple):
    id: str
    name: str
    area: str
    point: tuple[float, float]
    names: tuple[str, ...]
    population: int


@lru_cache(maxsize=1)
def settlements() -> tuple[Entry, ...]:
    with Path(__file__).with_name("nepal_places.csv").open(encoding="utf-8") as src:
        return tuple(
            Entry(
                f"geonames-{row['geoname_id']}",
                row["name"],
                row["area"],
                (float(row["longitude"]), float(row["latitude"])),
                tuple(
                    n.casefold() for n in (row["name"], *row["aliases"].split("|")) if n
                ),
                int(row["population"]),
            )
            for row in csv.DictReader(src)
        )


def find_starting_places(query: str, db: Session) -> list[StartingPlace]:
    name, _, area = query.casefold().strip().partition(",")
    name, area = name.strip(), area.strip()
    if len(name) < 2:
        return []
    rows = db.execute(
        select(
            Destination.id,
            Destination.name_en,
            Destination.name_ne,
            Destination.district,
            Destination.longitude,
            Destination.latitude,
        ).where(
            Destination.is_active,
            Destination.longitude.is_not(None),
            Destination.latitude.is_not(None),
        )
    )
    catalog = (
        Entry(
            key,
            en,
            district or "",
            (float(lon), float(lat)),
            tuple(n.casefold() for n in (en, ne) if n),
            0,
        )
        for key, en, ne, district, lon, lat in rows
    )
    matches = []
    for entry in chain(catalog, settlements()):
        if area and area not in entry.area.casefold():
            continue
        exact = name in entry.names
        if exact or any(n.startswith(name) for n in entry.names):
            matches.append((not exact, -entry.population, entry.name, entry.id, entry))
    return [
        StartingPlace(
            id=e.id,
            name=e.name,
            area=e.area,
            coordinates=e.point,
            exact_match=not partial,
        )
        for partial, _, _, _, e in sorted(matches)[:10]
    ]
