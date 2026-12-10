"""Load estimated cost bands and corroborated destination months in one transaction."""

import csv
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models import Destination, DestinationMonth
from app.services.destinations.import_csv import ImportDataError

MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
LABELS = {"Peak", "Shoulder", "Low(monsoon)"}
SOURCE = "TripSathi_Destinations_Cost_Seasonal.csv"


def read_rows(path: Path, required: set[str]) -> dict[str, dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as source:
        reader = csv.DictReader(source)
        if not required.issubset(reader.fieldnames or []):
            raise ImportDataError(f"Missing columns in {path.name}")
        rows = {}
        for row in reader:
            key = row["id"]
            if not key or key in rows or None in row or None in row.values():
                raise ImportDataError(
                    f"Invalid or duplicate row {key!r} in {path.name}"
                )
            rows[key] = row
        return rows


def cost_estimate(row: dict[str, str]) -> tuple[Decimal, str]:
    try:
        low, high = (
            Decimal(row[f"est_daily_cost_npr_{bound}"]) for bound in ("low", "high")
        )
        if not (low.is_finite() and high.is_finite() and 0 < low <= high < 10**10):
            raise ValueError
        if any(x != x.quantize(Decimal(".01")) for x in (low, high)):
            raise ValueError
    except (InvalidOperation, ValueError) as error:
        raise ImportDataError(f"Invalid daily costs for {row['id']}") from error
    assumption = (
        f"{SOURCE}, row {row['id']}: estimated daily range NPR {low:,f}–{high:,f}. "
        "Uses the upper estimate for budget checks. "
        "Entry and permit fees are not separately added."
    )
    return high, assumption


def month_records(row: dict[str, str], evidence: dict[str, str] | None) -> list[dict]:
    labels = {}
    for item in row["seasonal_monthly"].split(","):
        month, _, label = item.strip().partition(":")
        if month not in MONTHS or label not in LABELS or month in labels:
            raise ImportDataError(f"Invalid month label for {row['id']}: {item}")
        labels[month] = label
    if len(labels) != 12:
        raise ImportDataError(f"Incomplete month coverage for {row['id']}")
    confirmed = set()
    if evidence:
        confirmed = {int(n) for n in evidence["recommended_months"].split()}
        if (
            not confirmed
            or not confirmed <= set(range(1, 13))
            or not evidence["source_url"].startswith("https://")
        ):
            raise ImportDataError(f"Invalid season evidence for {row['id']}")
    records = []
    for number, month in enumerate(MONTHS, 1):
        peak = labels[month] == "Peak"
        supported = peak and number in confirmed
        records.append(
            {
                "destination_id": row["id"],
                "month": number,
                "suitability": "suitable" if supported else "unknown",
                "source_reference": evidence["source_reference"]
                if supported
                else SOURCE,
                "source_url": evidence["source_url"] if supported else None,
                "source_retrieved_at": date.fromisoformat(evidence["retrieved_at"])
                if supported
                else None,
                "evidence_notes": f"{SOURCE}, {row['id']}, {month}: {labels[month]}. "
                + (
                    "Also within the published destination season."
                    if supported
                    else "Suitability unconfirmed."
                ),
            }
        )
    return records


def import_planning(db: Session, catalog: Path, planning: Path, sources: Path) -> int:
    base = read_rows(catalog, {"id", "name_en"})
    rows = read_rows(
        planning,
        {
            "id",
            "name_en",
            "est_daily_cost_npr_low",
            "est_daily_cost_npr_high",
            "seasonal_monthly",
        },
    )
    evidence = read_rows(
        sources,
        {"id", "recommended_months", "source_reference", "source_url", "retrieved_at"},
    )
    if rows.keys() != base.keys() or not evidence.keys() <= rows.keys():
        raise ImportDataError(
            "Planning and catalog IDs must match and contain every evidence ID"
        )
    updates = {}
    for key, row in rows.items():
        if row["name_en"] != base[key]["name_en"]:
            raise ImportDataError(f"Destination identity mismatch at {key}")
        updates[key] = (*cost_estimate(row), month_records(row, evidence.get(key)))

    query = (
        select(Destination)
        .where(Destination.id.in_(rows), ~Destination.planning_seed_applied)
        .order_by(Destination.id)
        .with_for_update()
    )
    changed = 0
    months = []
    for destination in db.scalars(query):
        high, note, monthly = updates[destination.id]
        if (
            destination.estimated_daily_cost_npr is None
            and destination.cost_assumption is None
        ):
            destination.estimated_daily_cost_npr = high
            destination.cost_assumption = note
        months.extend(monthly)
        destination.planning_seed_applied = True
        changed += 1
    if months:
        db.execute(
            insert(DestinationMonth)
            .values(months)
            .on_conflict_do_nothing(index_elements=["destination_id", "month"])
        )
    return changed


if __name__ == "__main__":
    with SessionLocal.begin() as session:
        count = import_planning(
            session,
            Path("/data/destinations.csv"),
            Path("/imports/planning.csv"),
            Path("/data/season_evidence.csv"),
        )
    print(f"Applied planning data to {count} destinations.")
