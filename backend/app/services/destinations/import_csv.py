"""Validate and idempotently import the approved destination CSV."""

import argparse
import csv
import logging
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models import Destination

logger = logging.getLogger(__name__)

REQUIRED_COLUMNS = {
    "id",
    "name_en",
    "name_ne",
    "district",
    "province",
    "latitude",
    "longitude",
    "altitude_m",
    "category_tags",
    "best_months",
    "typical_stay_days",
    "daily_budget_tier",
    "difficulty",
    "nearest_transport_hub",
    "travel_from_kathmandu",
    "source",
    "data_status",
    "verified_fields",
    "notes",
}
STATUS_VALUES = {
    "verified": "verified",
    "partly verified": "partly_verified",
    "approximate": "approximate",
    "unknown": "unknown",
}


class ImportDataError(ValueError):
    """The supplied CSV is malformed or contains unsupported metadata."""


def _optional_text(value: str | None) -> str | None:
    text = (value or "").strip()
    return text or None


def _optional_decimal(value: str | None, *, field: str, line: int) -> Decimal | None:
    text = _optional_text(value)
    if text is None:
        return None
    try:
        number = Decimal(text)
    except InvalidOperation as error:
        raise ImportDataError(f"Line {line}: invalid {field}: {text!r}") from error
    if not number.is_finite():
        raise ImportDataError(f"Line {line}: {field} must be finite")
    return number


def _optional_integer(value: str | None, *, field: str, line: int) -> int | None:
    text = _optional_text(value)
    if text is None:
        return None
    try:
        return int(text)
    except ValueError as error:
        raise ImportDataError(f"Line {line}: invalid {field}: {text!r}") from error


def read_destination_csv(path: Path) -> list[dict[str, Any]]:
    """Read and validate source rows without inventing missing estimates."""

    try:
        source = path.open(encoding="utf-8-sig", newline="")
    except OSError as error:
        raise ImportDataError(f"Could not open destination CSV: {path}") from error

    with source:
        reader = csv.DictReader(source)
        columns = set(reader.fieldnames or [])
        missing_columns = REQUIRED_COLUMNS - columns
        if missing_columns:
            missing = ", ".join(sorted(missing_columns))
            raise ImportDataError(f"CSV is missing required columns: {missing}")

        records: list[dict[str, Any]] = []
        seen_ids: set[str] = set()
        for line, row in enumerate(reader, start=2):
            if None in row:
                raise ImportDataError(f"Line {line}: row has more values than headers")
            destination_id = (row.get("id") or "").strip()
            name_en = (row.get("name_en") or "").strip()
            if not destination_id or not name_en:
                raise ImportDataError(f"Line {line}: id and name_en are required")
            if len(destination_id) > 20:
                raise ImportDataError(f"Line {line}: id exceeds 20 characters")
            if destination_id in seen_ids:
                raise ImportDataError(
                    f"Line {line}: duplicate destination id {destination_id!r}"
                )
            seen_ids.add(destination_id)

            status_text = (row.get("data_status") or "unknown").strip().casefold()
            data_status = STATUS_VALUES.get(status_text)
            if data_status is None:
                raise ImportDataError(
                    f"Line {line}: unsupported data_status {status_text!r}"
                )

            tags = sorted(
                {
                    tag.strip().casefold()
                    for tag in (row.get("category_tags") or "").split(";")
                    if tag.strip()
                }
            )
            source_reference = _optional_text(row.get("source"))
            best_months = _optional_text(row.get("best_months"))
            notes = _optional_text(row.get("notes"))
            if best_months:
                claim = f"Best months supplied by CSV (unverified): {best_months}"
                notes = f"{notes}\n{claim}" if notes else claim

            latitude = _optional_decimal(
                row.get("latitude"), field="latitude", line=line
            )
            longitude = _optional_decimal(
                row.get("longitude"), field="longitude", line=line
            )
            if latitude is not None and not Decimal(-90) <= latitude <= Decimal(90):
                raise ImportDataError(
                    f"Line {line}: latitude must be between -90 and 90"
                )
            if longitude is not None and not Decimal(-180) <= longitude <= Decimal(180):
                raise ImportDataError(
                    f"Line {line}: longitude must be between -180 and 180"
                )
            typical_stay_days = _optional_integer(
                row.get("typical_stay_days"), field="typical_stay_days", line=line
            )
            if typical_stay_days is not None and typical_stay_days <= 0:
                raise ImportDataError(
                    f"Line {line}: typical_stay_days must be positive"
                )

            records.append(
                {
                    "id": destination_id,
                    "name_en": name_en,
                    "name_ne": _optional_text(row.get("name_ne")),
                    "district": _optional_text(row.get("district")),
                    "province": _optional_text(row.get("province")),
                    "latitude": latitude,
                    "longitude": longitude,
                    "altitude_m": _optional_integer(
                        row.get("altitude_m"), field="altitude_m", line=line
                    ),
                    "tags": tags,
                    "typical_stay_days": typical_stay_days,
                    "daily_budget_tier": _optional_text(row.get("daily_budget_tier")),
                    "difficulty": _optional_text(row.get("difficulty")),
                    "nearest_transport_hub": _optional_text(
                        row.get("nearest_transport_hub")
                    ),
                    "travel_from_kathmandu": _optional_text(
                        row.get("travel_from_kathmandu")
                    ),
                    "source_reference": source_reference,
                    "data_status": data_status,
                    "verified_fields": sorted(
                        {
                            item.strip().casefold()
                            for item in (row.get("verified_fields") or "").split(";")
                            if item.strip()
                        }
                    ),
                    "notes": notes,
                    "is_active": True,
                }
            )
    return records


def import_destinations(
    session: Session, path: Path, *, update_existing: bool = False
) -> int:
    """Insert validated rows; optionally update matching IDs in one transaction."""

    records = read_destination_csv(path)
    if not records:
        return 0

    statement = insert(Destination).values(records)
    if update_existing:
        update_values = {
            field: getattr(statement.excluded, field)
            for field in records[0]
            if field not in {"id", "is_active"}
        }
        update_values["updated_at"] = func.now()
        statement = statement.on_conflict_do_update(
            index_elements=[Destination.id],
            set_=update_values,
        )
    else:
        statement = statement.on_conflict_do_nothing(index_elements=[Destination.id])
    session.execute(statement)
    return len(records)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "csv_path",
        nargs="?",
        type=Path,
        default=Path("/data/destinations.csv"),
        help="CSV file path (default: /data/destinations.csv in Compose)",
    )
    parser.add_argument(
        "--update-existing",
        action="store_true",
        help=(
            "update existing destination fields; does not reactivate soft-deleted rows"
        ),
    )
    args = parser.parse_args()
    try:
        with SessionLocal.begin() as session:
            processed = import_destinations(
                session, args.csv_path, update_existing=args.update_existing
            )
    except ImportDataError as error:
        parser.error(str(error))
    logger.info("Processed %d validated destination records", processed)
    print(f"Processed {processed} validated destination records.")


if __name__ == "__main__":
    main()
