"""Coverage of the supplied CSV and the conservative pilot eligibility policy."""

from decimal import Decimal
from pathlib import Path

import pytest

from app.schemas.recommendations import TravelerProfile
from app.services.destinations.import_csv import ImportDataError
from app.services.destinations.import_planning import (
    cost_estimate,
    month_records,
    read_rows,
)
from app.services.recommendations.index import DestinationIndex
from app.services.recommendations.ranking import (
    CatalogRecord,
    baseline_order,
    recommend,
)

ROOT = Path(__file__).resolve().parents[2]
ROWS = read_rows(ROOT / "docs/TripSathi_Destinations_Cost_Seasonal.csv", {"id"})
SOURCES = read_rows(ROOT / "data/season_evidence.csv", {"id"})


def test_supplied_csv_matches_catalog_and_produces_evidenced_pilot():
    catalog = read_rows(ROOT / "data/destinations.csv", {"id"})
    assert ROWS.keys() == catalog.keys()
    suitable = []
    for key, row in ROWS.items():
        assert all(row[k] == v for k, v in catalog[key].items())
        high, note = cost_estimate(row)
        assert high == Decimal(row["est_daily_cost_npr_high"])
        assert key in note
        months = month_records(row, SOURCES.get(key))
        assert [m["month"] for m in months] == list(range(1, 13))
        suitable += [m for m in months if m["suitability"] == "suitable"]
    assert {m["destination_id"] for m in suitable} == SOURCES.keys()
    assert all(m["source_url"] and m["source_retrieved_at"] for m in suitable)
    assert len({m["destination_id"] for m in suitable if m["month"] == 4}) >= 3


def test_april_trekking_profile_against_the_supplied_catalog():
    records = []
    for key, row in ROWS.items():
        cost, assumption = cost_estimate(row)
        april = month_records(row, SOURCES.get(key))[3]
        records.append(
            CatalogRecord(
                key,
                row["name_en"],
                row["category_tags"].split(";"),
                cost,
                april["suitability"],
                april["source_url"],
                assumption,
            )
        )
    index = DestinationIndex.build({record.id: record.tags for record in records})
    profile = TravelerProfile(
        budget_min_npr=0,
        budget_max_npr=50000,
        trip_days=3,
        travel_month=4,
        interests=["trekking"],
    )
    result = recommend(index, records, profile)
    assert not result.budget_relaxed
    assert len(result.results) == 7
    rara = result.results[0]
    assert (rara.destination_id, rara.estimated_trip_cost_npr) == ("D048", 46500)
    assert rara.score == pytest.approx(0.7753619322)
    assert baseline_order(result) == [
        "D007",
        "D023",
        "D048",
        "D055",
        "D061",
        "D062",
        "D068",
    ]


def test_peak_month_alone_is_not_evidence_and_conflicts_remain_unknown():
    assert all(m["suitability"] == "unknown" for m in month_records(ROWS["D001"], None))
    # CSV says peak in April for Koshi Tappu. NTB corroborates October–March.
    months = month_records(ROWS["D003"], SOURCES["D003"])
    assert months[3]["suitability"] == "unknown"
    assert months[2]["suitability"] == "suitable"


@pytest.mark.parametrize("value", ["NaN", "-5", "", "1", "Infinity"])
def test_invalid_cost_band_is_rejected(value):
    with pytest.raises(ImportDataError):
        cost_estimate(ROWS["D001"] | {"est_daily_cost_npr_high": value})


def test_invalid_month_coverage_is_rejected():
    for labels in ["Jan:Peak,Jan:Peak", "Jan:Peak", "Nov:Unsafe"]:
        with pytest.raises(ImportDataError):
            month_records(ROWS["D001"] | {"seasonal_monthly": labels}, None)
