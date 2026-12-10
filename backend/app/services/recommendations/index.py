"""Build and atomically publish the destination TF-IDF index outside HTTP requests."""

import argparse
import hashlib
import json
import math
import os
from collections import Counter
from collections.abc import Mapping, Sequence
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Annotated, Literal, Self

from pydantic import BaseModel, Field, FiniteFloat, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Destination

DEFAULT_INDEX = Path("/app/index/destinations.json")
Weight = Annotated[FiniteFloat, Field(ge=0)]


def normalized_tags(tags: Sequence[str]) -> list[str]:
    return [tag.strip().casefold() for tag in tags if tag.strip()]


def fingerprint(documents: Mapping[str, Sequence[str]]) -> str:
    rows = [(key, sorted(normalized_tags(documents[key]))) for key in sorted(documents)]
    encoded = json.dumps(rows, separators=(",", ":"), ensure_ascii=False).encode()
    return hashlib.sha256(encoded).hexdigest()


class DestinationIndex(BaseModel):
    format_version: Literal[1]
    catalog_fingerprint: str = Field(pattern=r"^[0-9a-f]{64}$")
    vocabulary: list[str]
    weights: dict[str, list[Weight]]

    @model_validator(mode="after")
    def check_columns(self) -> Self:
        if self.vocabulary != sorted(set(self.vocabulary)):
            raise ValueError("Index vocabulary must be unique and sorted")
        if any(len(row) != len(self.vocabulary) for row in self.weights.values()):
            raise ValueError("Index rows must align with the vocabulary")
        return self

    @classmethod
    def build(cls, documents: Mapping[str, Sequence[str]]) -> Self:
        counts = {
            key: Counter(normalized_tags(documents[key])) for key in sorted(documents)
        }
        frequency = Counter(tag for row in counts.values() for tag in row)
        vocabulary = sorted(frequency)
        idf = {tag: math.log10(len(counts) / frequency[tag]) for tag in vocabulary}
        return cls(
            format_version=1,
            catalog_fingerprint=fingerprint(documents),
            vocabulary=vocabulary,
            weights={
                key: [row[tag] * idf[tag] for tag in vocabulary]
                for key, row in counts.items()
            },
        )

    def publish(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
            temporary = Path(stream.name)
        try:
            temporary.write_text(self.model_dump_json(), encoding="utf-8")
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)

    @classmethod
    def load(cls, path: Path) -> Self:
        return cls.model_validate_json(path.read_bytes())


def active_documents(db: Session) -> dict[str, list[str]]:
    query = select(Destination.id, Destination.tags).where(Destination.is_active)
    return {key: tags for key, tags in db.execute(query)}


def main() -> None:
    from app.db.session import SessionLocal

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_INDEX)
    args = parser.parse_args()
    with SessionLocal() as db:
        index = DestinationIndex.build(active_documents(db))
    index.publish(args.output)
    print(
        f"{len(index.weights)} destinations, {len(index.vocabulary)} tags, "
        f"SHA-256 {index.catalog_fingerprint}"
    )


if __name__ == "__main__":
    main()
