"""Freeze the active recommendation inputs in one PostgreSQL transaction."""

import hashlib
import json
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path
from typing import Literal

from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.schemas import recommendations
from app.services.recommendations import catalog, index, ranking
from app.services.recommendations.index import DestinationIndex
from app.services.recommendations.ranking import CatalogRecord


def ranker_revision() -> str:
    digest = hashlib.sha256()
    for module in (catalog, index, ranking, recommendations):
        digest.update(Path(module.__file__).read_bytes())
    return digest.hexdigest()


class Snapshot(BaseModel):
    format_version: Literal[1]
    ranker_revision: str
    catalog_fingerprint: str
    destinations: list[CatalogRecord]
    suitable_months: dict[int, dict[str, str]]

    def records(self, month: int) -> list[CatalogRecord]:
        sources = self.suitable_months[month]
        return [
            replace(row, suitability="suitable", month_source=sources[row.id])
            if row.id in sources
            else row
            for row in self.destinations
        ]

    def build_index(self) -> DestinationIndex:
        artifact = index_for(self.destinations)
        if artifact.catalog_fingerprint != self.catalog_fingerprint:
            raise ValueError("Snapshot tag fingerprint does not match the catalog")
        if self.ranker_revision != ranker_revision():
            raise ValueError("Use the ranker revision that produced the snapshot")
        return artifact


def index_for(records: Sequence[CatalogRecord]) -> DestinationIndex:
    return DestinationIndex.build({row.id: row.tags for row in records})


def freeze(db: Session) -> Snapshot:
    db.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"))
    records = sorted(catalog.catalog_records(db, None), key=lambda row: row.id)
    months = {}
    for month in range(1, 13):
        months[month] = {
            row.id: row.month_source
            for row in catalog.catalog_records(db, month)
            if row.suitability == "suitable" and (row.month_source or "").strip()
        }
    return Snapshot(
        format_version=1,
        ranker_revision=ranker_revision(),
        catalog_fingerprint=index_for(records).catalog_fingerprint,
        destinations=records,
        suitable_months=months,
    )


if __name__ == "__main__":
    from app.db.session import SessionLocal

    with SessionLocal() as db:
        print(json.dumps(freeze(db).model_dump(mode="json"), sort_keys=True))
