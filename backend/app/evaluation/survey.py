"""Prepare blinded survey sheets and evaluate the frozen rankings offline."""

import argparse
import csv
import hashlib
import json
import math
import random
import sys
from collections.abc import Sequence
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory
from typing import Annotated

from pydantic import UUID4, BaseModel, ConfigDict, Field, StrictBool, model_validator

from app.evaluation.snapshot import Snapshot
from app.schemas.recommendations import TravelerProfile
from app.services.recommendations.index import DestinationIndex
from app.services.recommendations.ranking import baseline_order, recommend

CUTOFFS = (3, 5, 10)
TARGET = 20
RELEVANT = 3
SHEET_FIELDS = ("destination_id", "name", "tags", "estimated_trip_npr", "stars")


class SurveyProfile(TravelerProfile):
    travel_month: Annotated[int, Field(ge=1, le=12, strict=True)]


class Participant(BaseModel):
    model_config = ConfigDict(extra="forbid")
    profile_id: UUID4
    consented: StrictBool
    profile: SurveyProfile

    @model_validator(mode="after")
    def require_consent(self):
        if not self.consented:
            raise ValueError("Explicit consent is required")
        return self


def pooled_rankings(snapshot: Snapshot, index: DestinationIndex, person: Participant):
    records = snapshot.records(person.profile.travel_month)
    result = recommend(index, records, person.profile)
    ranked = {
        "tfidf": [row.destination_id for row in result.results[:10]],
        "baseline": baseline_order(result)[:10],
    }
    pool = sorted(set(ranked["tfidf"]) | set(ranked["baseline"]))
    seed = person.profile_id.hex
    random.Random(seed).shuffle(pool)
    records_by_id = {row.id: row for row in records}
    sheet = [
        {
            "destination_id": key,
            "name": records_by_id[key].name,
            "tags": ", ".join(records_by_id[key].tags),
            "estimated_trip_npr": str(
                records_by_id[key].daily_cost * person.profile.trip_days
            ),
            "stars": "",
        }
        for key in pool
    ]
    return ranked, sheet


def prepare(root: Path, person: Participant, digest: str, sheet: list[dict]) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    dest = root / str(person.profile_id)
    if dest.exists():
        raise ValueError("This participant already has a survey packet")
    manifest = {
        "participant": person.model_dump(mode="json"),
        "snapshot_sha256": digest,
        "shuffle_seed": person.profile_id.hex,
    }
    with TemporaryDirectory(dir=root) as tmp:
        packet = Path(tmp) / "packet"
        packet.mkdir()
        (packet / "manifest.json").write_text(json.dumps(manifest, indent=2))
        with (packet / "sheet.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, SHEET_FIELDS)
            writer.writeheader()
            writer.writerows(sheet)
        packet.rename(dest)
    return dest


def read_judgments(path: Path, expected: list[dict]) -> dict[str, int]:
    answers = {}
    catalog = {row["destination_id"]: row for row in expected}
    seen = set()
    with path.open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != list(SHEET_FIELDS):
            raise ValueError("Survey columns differ from the blinded sheet")
        for row in reader:
            key = row["destination_id"]
            if key not in catalog or key in seen:
                raise ValueError("Duplicate or unexpected destination in survey")
            seen.add(key)
            value = row.pop("stars")
            if row != {k: v for k, v in catalog[key].items() if k != "stars"}:
                raise ValueError(
                    "Destination information differs from the frozen sheet"
                )
            if value is None or value.strip() not in ("", "0", "1", "2", "3", "4", "5"):
                raise ValueError("Use a whole star rating from 0 to 5 or a blank cell")
            if value.strip():
                answers[key] = int(value)
    return answers


def metrics(order: Sequence[str], judgments: dict[str, int], k: int):
    def dcg(stars):
        return sum((2**s - 1) / math.log2(i + 2) for i, s in enumerate(stars))

    actual = [judgments[key] for key in order[:k]]
    ideal = dcg(sorted(judgments.values(), reverse=True)[:k])
    return {
        "precision": sum(s >= RELEVANT for s in actual) / k,
        "ndcg": dcg(actual) / ideal if ideal else 0.0,
    }


def evaluate(root: Path, snapshot: Snapshot, index: DestinationIndex, digest: str):
    coverage = []
    scores = []
    for folder in sorted(root.iterdir()):
        if not folder.is_dir():
            continue
        manifest = json.loads((folder / "manifest.json").read_text())
        person = Participant.model_validate(manifest["participant"])
        if (
            folder.name != str(person.profile_id)
            or manifest["shuffle_seed"] != person.profile_id.hex
        ):
            raise ValueError("Participant ID or recorded shuffle seed differs")
        if manifest["snapshot_sha256"] != digest:
            raise ValueError("Survey used a different frozen snapshot")
        rankings, sheet = pooled_rankings(snapshot, index, person)
        answers = read_judgments(folder / "sheet.csv", sheet)
        status = "empty" if not sheet else "incomplete"
        if sheet and len(answers) == len(sheet):
            status = "completed"
            for name, order in rankings.items():
                for k in CUTOFFS:
                    scores.append(
                        dict(
                            profile_id=folder.name,
                            ranker=name,
                            k=k,
                            **metrics(order, answers, k),
                        )
                    )
        coverage.append(
            dict(
                profile_id=folder.name,
                status=status,
                pooled=len(sheet),
                judged=len(answers),
                zero_ideal=status == "completed" and not any(answers.values()),
            )
        )

    macro = []
    for name in ("tfidf", "baseline"):
        for k in CUTOFFS:
            rows = [row for row in scores if row["ranker"] == name and row["k"] == k]
            if rows:
                macro.append(
                    dict(
                        ranker=name,
                        k=k,
                        precision=mean(r["precision"] for r in rows),
                        ndcg=mean(r["ndcg"] for r in rows),
                    )
                )
    pooled = sum(p["pooled"] for p in coverage)
    judged = sum(p["judged"] for p in coverage)
    completed = sum(p["status"] == "completed" for p in coverage)
    return {
        "protocol": "phase4-evaluation-protocol",
        "rankers": ["tfidf", "baseline"],
        "tie_break": "destination_id ascending",
        "pool_depth": 10,
        "filters": {
            "sourced_month": True,
            "budget": "total upper NPR",
            "relaxation": "one 20% increase if fewer than 3 qualify",
        },
        "cutoffs": CUTOFFS,
        "relevant_from": RELEVANT,
        "target": TARGET,
        "consented": len(coverage),
        "completed": completed,
        "excluded": len(coverage) - completed,
        "empty_pools": sum(p["status"] == "empty" for p in coverage),
        "all_zero_ideals": sum(p["zero_ideal"] for p in coverage),
        "enrollment_shortfall": max(0, TARGET - len(coverage)),
        "incomplete": sum(p["status"] == "incomplete" for p in coverage),
        "pooled": pooled,
        "judged": judged,
        "coverage": judged / pooled if pooled else None,
        "snapshot_sha256": digest,
        "index_format": index.format_version,
        "index_fingerprint": index.catalog_fingerprint,
        "ranker_revision": snapshot.ranker_revision,
        "profiles": coverage,
        "scores": scores,
        "macro": macro,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    prep = sub.add_parser("prepare")
    prep.add_argument("participant", type=Path)
    report = sub.add_parser("report")
    report.add_argument("--format", choices=("json", "csv"), default="json")
    for cmd in (prep, report):
        cmd.add_argument("snapshot", type=Path)
        cmd.add_argument("packets", type=Path)
    args = parser.parse_args()
    raw = args.snapshot.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    snapshot = Snapshot.model_validate_json(raw)
    index = snapshot.build_index()
    if args.command == "prepare":
        person = Participant.model_validate_json(args.participant.read_bytes())
        _, sheet = pooled_rankings(snapshot, index, person)
        print(prepare(args.packets, person, digest, sheet))
        return
    result = evaluate(args.packets, snapshot, index, digest)
    if args.format == "json":
        print(json.dumps(result, indent=2))
    else:
        writer = csv.DictWriter(
            sys.stdout,
            [
                "scope",
                "profile_id",
                "ranker",
                "k",
                "precision",
                "ndcg",
                "snapshot_sha256",
                "index_fingerprint",
                "ranker_revision",
            ],
        )
        writer.writeheader()
        versions = {
            k: result[k]
            for k in ("snapshot_sha256", "index_fingerprint", "ranker_revision")
        }
        for scope in ("scores", "macro"):
            for row in result[scope]:
                writer.writerow({"scope": scope, **versions, **row})


if __name__ == "__main__":
    main()
