"""Synthetic survey fixtures only. No participant data is used in these tests."""

import csv
import json
from decimal import Decimal
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.evaluation.snapshot import Snapshot, index_for, ranker_revision
from app.evaluation.survey import (
    SHEET_FIELDS,
    Participant,
    evaluate,
    metrics,
    pooled_rankings,
    prepare,
    read_judgments,
)
from app.services.recommendations.ranking import CatalogRecord


def participant(month=4, **changes):
    return Participant.model_validate(
        {
            "profile_id": str(uuid4()),
            "consented": True,
            "profile": {
                "interests": ["lake"],
                "budget_min_npr": 0,
                "budget_max_npr": 200,
                "trip_days": 2,
                "travel_month": month,
            },
        }
        | changes
    )


@pytest.fixture
def snapshot():
    places = [
        CatalogRecord(
            str(i), f"Fixture {i}", ["lake"] if i % 2 else ["city"], Decimal("50")
        )
        for i in range(15)
    ]
    return Snapshot(
        format_version=1,
        destinations=places,
        ranker_revision=ranker_revision(),
        catalog_fingerprint=index_for(places).catalog_fingerprint,
        suitable_months={4: {p.id: "fixture source" for p in places}, 7: {}},
    )


def test_hand_calculated_metrics():
    # Gains in result order are 1, 7. Ideal puts the third pool member (gain 31) first.
    scores = metrics(["A", "B"], {"A": 1, "B": 3, "C": 5}, 3)
    assert scores["precision"] == pytest.approx(1 / 3)
    # log2 discounts of ranks 1/2/3 are 1, 0.63092975, 0.5.
    assert scores["ndcg"] == pytest.approx(
        (1 + 7 * 0.63092975) / (31 + 7 * 0.63092975 + 0.5)
    )
    assert metrics(["B"], {"B": 0}, 5) == {"precision": 0, "ndcg": 0}


def write_sheet(path, rows):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, SHEET_FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def test_blinded_packets_coverage_and_macro(tmp_path, snapshot):
    index = snapshot.build_index()
    for stars in ("3", "0", "", None):
        person = participant(month=7 if stars is None else 4)
        ranked, sheet = pooled_rankings(snapshot, index, person)
        assert pooled_rankings(snapshot, index, person) == (ranked, sheet)
        assert {r["destination_id"] for r in sheet} == set(ranked["tfidf"]) | set(
            ranked["baseline"]
        )
        packet = prepare(tmp_path, person, "frozen", sheet)
        with pytest.raises(ValueError, match="already"):
            prepare(tmp_path, person, "frozen", sheet)
        for r in sheet:
            assert tuple(r) == SHEET_FIELDS
            r["stars"] = stars
        if stars == "":
            sheet[0]["stars"] = "0"
            sheet.pop()  # A missing row also stays unjudged.
        write_sheet(packet / "sheet.csv", sheet)
    result = evaluate(tmp_path, snapshot, index, "frozen")
    assert result["consented"] == 4 and result["completed"] == 2
    assert result["empty_pools"] == 1 and result["excluded"] == 2
    assert result["all_zero_ideals"] == 1
    assert len(result["scores"]) == 12 and len(result["macro"]) == 6
    assert all(r["precision"] == 0.5 and r["ndcg"] == 0.5 for r in result["macro"])
    pooled = next(r["pooled"] for r in result["profiles"] if r["status"] == "completed")
    assert result["coverage"] == pytest.approx((2 * pooled + 1) / (3 * pooled))
    with pytest.raises(ValueError, match="different frozen"):
        evaluate(tmp_path, snapshot, index, "different")


@pytest.mark.parametrize("bad", ["6", "3.5", "-1", "NaN", "two"])
def test_reject_malformed_sheet(tmp_path, bad):
    row = dict.fromkeys(SHEET_FIELDS, "fixture") | {"stars": ""}
    path = tmp_path / "sheet.csv"
    write_sheet(path, [row | {"stars": bad}])
    with pytest.raises(ValueError, match="whole star"):
        read_judgments(path, [row])
    for rows in (
        [row, row],
        [row | {"destination_id": "new"}],
        [row | {"name": "changed"}],
    ):
        write_sheet(path, rows)
        with pytest.raises(ValueError):
            read_judgments(path, [row])


def test_no_participants_and_mismatched_revision(tmp_path, snapshot):
    result = evaluate(tmp_path, snapshot, snapshot.build_index(), "frozen")
    assert result["coverage"] is None and result["scores"] == result["macro"] == []
    assert result["consented"] == 0 and result["enrollment_shortfall"] == 20
    snapshot.ranker_revision = "changed"
    with pytest.raises(ValueError, match="ranker revision"):
        snapshot.build_index()


@pytest.mark.parametrize(
    "changes",
    [{"consented": False}, {"consented": "true"}, {"email": "fixture@example.test"}],
)
def test_consent_and_anonymity_required(changes):
    with pytest.raises(ValidationError):
        participant(**changes)
    with pytest.raises(ValidationError):
        participant(month=None)


def test_packet_seed_checked(tmp_path, snapshot):
    person = participant()
    index = snapshot.build_index()
    folder = prepare(
        tmp_path, person, "frozen", pooled_rankings(snapshot, index, person)[1]
    )
    path = folder / "manifest.json"
    manifest = json.loads(path.read_bytes())
    manifest["shuffle_seed"] = "changed"
    path.write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match="seed"):
        evaluate(tmp_path, snapshot, index, "frozen")


def test_pool_includes_unique_items_from_both_top_tens():
    rows = [
        CatalogRecord(
            f"D{i:02}", f"Fixture {i}", ["rare" if i == 10 else "common"], Decimal("10")
        )
        for i in range(11)
    ]
    snap = Snapshot(
        format_version=1,
        destinations=rows,
        ranker_revision=ranker_revision(),
        catalog_fingerprint=index_for(rows).catalog_fingerprint,
        suitable_months={4: {row.id: "source" for row in rows}},
    )
    person = participant()
    person.profile.interests = ["common", "rare", "rare"]
    orders, sheet = pooled_rankings(snap, snap.build_index(), person)
    assert orders["tfidf"][0] == "D10" and "D10" not in orders["baseline"]
    assert len({r["destination_id"] for r in sheet}) == len(sheet) == 11
