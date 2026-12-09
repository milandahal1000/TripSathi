"""Tests for destination CSV validation and PostgreSQL upsert behavior."""

import csv
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy.dialects import postgresql

from app.services.destinations.import_csv import (
    ImportDataError,
    import_destinations,
    read_destination_csv,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATASET = PROJECT_ROOT / "data" / "destinations.csv"


def _project_rows(limit: int) -> list[dict[str, str]]:
    with DATASET.open(encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source))[:limit]


def test_project_csv_is_validated_without_filling_unknown_estimates() -> None:
    records = read_destination_csv(DATASET)

    assert len(records) == 162
    assert records[0]["id"] == "D001"
    assert records[0]["tags"] == ["cultural", "hidden gem"]
    assert records[0]["data_status"] == "approximate"
    assert records[2]["data_status"] == "partly_verified"
    assert (
        "Best months supplied by CSV (unverified): Mar-May;Oct-Nov"
        in records[0]["notes"]
    )
    assert records[0]["source_reference"].startswith("Wikipedia:")
    assert "estimated_daily_cost_npr" not in records[0]
    assert "visit_duration_minutes" not in records[0]
    assert "source_url" not in records[0]


def test_csv_rejects_duplicate_ids(tmp_path: Path) -> None:
    rows = _project_rows(2)
    rows[1]["id"] = rows[0]["id"]
    path = tmp_path / "duplicate.csv"
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    with pytest.raises(ImportDataError, match="duplicate destination id"):
        read_destination_csv(path)


def test_csv_rejects_invalid_coordinates(tmp_path: Path) -> None:
    rows = _project_rows(1)
    rows[0]["latitude"] = "north"
    path = tmp_path / "invalid.csv"
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    with pytest.raises(ImportDataError, match="invalid latitude"):
        read_destination_csv(path)


class StatementRecorder:
    def __init__(self) -> None:
        self.statement: Any = None

    def execute(self, statement: Any) -> None:
        self.statement = statement


def test_default_import_skips_existing_ids(tmp_path: Path) -> None:
    rows = _project_rows(1)
    path = tmp_path / "one.csv"
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    session = StatementRecorder()

    processed = import_destinations(session, path)  # type: ignore[arg-type]
    sql = str(
        session.statement.compile(
            dialect=postgresql.dialect(), compile_kwargs={"literal_binds": True}
        )
    )

    assert processed == 1
    assert "ON CONFLICT (id) DO NOTHING" in sql


def test_explicit_update_does_not_reactivate_soft_deleted_rows(tmp_path: Path) -> None:
    rows = _project_rows(1)
    path = tmp_path / "one.csv"
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    session = StatementRecorder()

    import_destinations(session, path, update_existing=True)  # type: ignore[arg-type]
    sql = str(
        session.statement.compile(
            dialect=postgresql.dialect(), compile_kwargs={"literal_binds": True}
        )
    )

    assert "ON CONFLICT (id) DO UPDATE" in sql
    assert "is_active =" not in sql
