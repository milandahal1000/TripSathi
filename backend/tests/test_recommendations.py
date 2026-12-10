"""Synthetic fixtures for the Phase 2 formula, eligibility and index lifecycle."""

from decimal import Decimal
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.schemas.recommendations import TravelerProfile
from app.services.recommendations.index import DestinationIndex, fingerprint
from app.services.recommendations.ranking import (
    CatalogRecord,
    StaleIndexError,
    baseline_order,
    recommend,
    season_for,
)


def profile(**changes) -> TravelerProfile:
    fields = dict(
        budget_min_npr="50",
        budget_max_npr="100",
        trip_days=2,
        travel_month=4,
        interests=["Lake", "temple", " temple "],
    )
    return TravelerProfile(**(fields | changes))


def place(key, tags=(), cost="30", suitability="suitable", source="fixture"):
    return CatalogRecord(
        key,
        key,
        list(tags),
        Decimal(cost) if cost is not None else None,
        suitability,
        source,
    )


def indexed(records):
    return DestinationIndex.build({item.id: item.tags for item in records})


def test_offline_raw_weight_and_persistent_column_alignment(tmp_path):
    documents = {
        f"D{i}": ["trekking", "Trekking"] if i < 5 else ["hidden gem"]
        for i in range(50)
    }
    index = DestinationIndex.build(documents)
    path = tmp_path / "index.json"
    index.publish(path)
    loaded = DestinationIndex.load(path)
    assert loaded == index
    assert loaded.vocabulary == ["hidden gem", "trekking"]
    assert loaded.weights["D0"][1] == pytest.approx(2)
    assert loaded.catalog_fingerprint == fingerprint(dict(reversed(documents.items())))
    assert loaded.catalog_fingerprint != fingerprint(dict(documents, D0=["trekking"]))


def test_failed_publication_preserves_last_index(tmp_path, monkeypatch):
    path = tmp_path / "index.json"
    first = DestinationIndex.build({"A": ["lake"]})
    first.publish(path)

    def fail_replace(*args):
        raise OSError("simulated storage failure")

    monkeypatch.setattr("app.services.recommendations.index.os.replace", fail_replace)
    with pytest.raises(OSError):
        DestinationIndex.build({}).publish(path)
    assert DestinationIndex.load(path) == first
    assert list(tmp_path.iterdir()) == [path]


def test_invalid_index_rejected(tmp_path: Path):
    path = tmp_path / "index.json"
    valid = DestinationIndex.build({"A": ["lake"]})
    for invalid in [
        {"format_version": 2},
        {"vocabulary": []},
        {"weights": {"A": [-1.0]}},
    ]:
        path.write_text(valid.model_copy(update=invalid).model_dump_json())
        with pytest.raises(ValidationError):
            DestinationIndex.load(path)


def test_worked_cosine_actual_tag_contributions_and_shared_baseline():
    records = [
        place("B", ["lake", "lake", "temple"]),
        place("A", ["temple", "temple", "lake"]),
        place("C", ["hidden gem"]),
    ]
    result = recommend(indexed(records), records, profile())
    assert not result.budget_relaxed
    assert [r.destination_id for r in result.results] == ["A", "B", "C"]
    second = result.results[1]
    assert second.score == pytest.approx(0.8)
    assert [term.contribution for term in second.contributions] == pytest.approx(
        [0.4, 0.4]
    )
    assert second.matched_tags == ["lake", "temple"]
    assert sum(term.contribution for term in second.contributions) == pytest.approx(
        second.score
    )
    assert baseline_order(result) == ["A", "B", "C"]


def test_one_relaxation_keeps_original_cost_month_and_evidence_boundaries():
    records = [
        place("A", cost="50.00"),
        place("B", cost="60.00"),
        place("C", cost="60.01"),
        place("D", cost=None),
        place("E", suitability="unsuitable"),
        place("F", suitability=None),
        place("G", source="   "),
        place("H", cost="0"),
    ]
    result = recommend(indexed(records), records, profile())
    assert result.budget_relaxed
    assert result.effective_cap_npr == Decimal("120.00")
    assert result.destinations_with_cost_and_suitable_month == 4
    assert [r.destination_id for r in result.results] == ["A", "B", "H"]
    assert baseline_order(result) == ["A", "B", "H"]
    first, relaxed, free = result.results
    assert first.within_original_budget
    assert not relaxed.within_original_budget
    assert relaxed.estimated_trip_cost_npr == Decimal("120.00")
    assert relaxed.over_budget_npr == Decimal("20.00")
    assert free.estimated_trip_cost_npr == 0


def test_three_inside_original_cap_excludes_fourth_even_if_interest_matches():
    records = [place(key, cost="50") for key in "ABC"] + [
        place("D", ["lake"], cost="55")
    ]
    result = recommend(indexed(records), records, profile())
    assert not result.budget_relaxed
    assert result.effective_cap_npr == result.original_cap_npr
    assert [item.destination_id for item in result.results] == list("ABC")


@pytest.mark.parametrize("optional_month", [{}, {"travel_month": None}])
def test_flexible_dates_skip_only_seasonal_filter(optional_month):
    traveler = TravelerProfile(
        **profile().model_dump(exclude={"travel_month"}), **optional_month
    )
    records = [
        place("A", cost="50", suitability=None, source=None),
        place("B", cost="60", suitability="unsuitable"),
        place("C", cost="60.01"),
        place("D", cost=None),
    ]
    result = recommend(indexed(records), records, traveler)
    assert result.travel_month is None and result.season is None
    assert result.candidates_before_budget == 3
    assert result.destinations_with_cost_and_suitable_month is None
    assert result.budget_relaxed and result.effective_cap_npr == 120
    assert [item.destination_id for item in result.results] == ["A", "B"]
    assert baseline_order(result) == ["A", "B"]
    assert all(
        item.suitability == "not_evaluated" and item.month_source is None
        for item in result.results
    )


@pytest.mark.parametrize("interests", [[], ["new tag"], ["lake"]])
def test_common_tag_or_unknown_profile_scores_zero_with_stable_ties(interests):
    records = [place("B", ["lake"]), place("A", ["lake"])]
    result = recommend(indexed(records), records, profile(interests=interests))
    assert [r.destination_id for r in result.results] == ["A", "B"]
    assert all(
        r.score_note and r.score == 0 and not r.contributions for r in result.results
    )


def test_empty_catalog_and_stale_index():
    empty = indexed([])
    assert recommend(empty, [], profile()).results == []
    with pytest.raises(StaleIndexError):
        recommend(empty, [place("new")], profile())
    with pytest.raises(StaleIndexError):
        recommend(indexed([place("old")]), [], profile())


@pytest.mark.parametrize(
    "changes",
    [
        {"trip_days": 0},
        {"travel_month": 0},
        {"travel_month": ""},
        {"travel_month": True},
        {"travel_month": 13},
        {"budget_min_npr": -1},
        {"budget_min_npr": 101},
        {"budget_max_npr": "100.001"},
        {"interests": "lake"},
    ],
)
def test_invalid_preferences(changes):
    with pytest.raises(ValidationError):
        profile(**changes)


def test_approved_seasons_cover_all_months():
    assert [season_for(i) for i in range(1, 13)] == (
        ["winter"] * 2
        + ["dry"] * 3
        + ["monsoon"] * 4
        + ["post-monsoon"] * 2
        + ["winter"]
    )


def test_baseline_counts_distinct_matches_while_cosine_uses_repetitions():
    records = [
        place("A", ["lake", "temple", "museum"]),
        place("B", ["lake"]),
        place("C", ["temple"]),
        place("D", ["museum"], suitability="unsuitable"),
    ]
    result = recommend(
        indexed(records), records, profile(interests=["lake"] * 5 + ["temple"])
    )
    assert [row.destination_id for row in result.results] == ["B", "A", "C"]
    assert baseline_order(result) == ["A", "B", "C"]
