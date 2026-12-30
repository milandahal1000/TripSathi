from math import log2

import pytest

from evaluate import compare, score


def test_precision_counts_partial_fits_but_ndcg_rewards_strong_ones_more():
    grades = {"A": 2, "B": 0, "C": 1, "D": 1}
    precision, ndcg = score(["C", "B", "A", "D"], grades)
    assert precision == pytest.approx(2 / 3)
    assert ndcg == pytest.approx((1 + 3 / 2) / (3 + 1 / log2(3) + 1 / 2))
    assert score(["A", "C", "D"], grades) == (1, 1)


def test_missing_slots_and_no_relevant_destinations():
    assert score(["A"], {"A": 1}) == (1 / 3, 1)
    assert score(["A"], {"A": 0}) == (0, 0)
    assert score([], {}) == (0, 0)


def test_planner_uses_shared_eligibility_and_penalizes_empty_slots():
    rows = [{"id": x, "overlap": int(x != "B")} for x in "ABC"]
    result = {
        "rankings": {"semantic": rows, "baseline": rows, "hybrid": rows[1:]},
        "estimates": {
            ref: {"status": state}
            for ref, state in zip(
                "ABC", ("unavailable", "incomplete", "over"), strict=True
            )
        },
    }
    grades = {"A": 2, "B": 2, "C": 1}
    full = compare(result, grades, planner=False)
    assert full["semantic"] == full["baseline"] == (["A", "B", "C"], 1, 1)
    cards = compare(result, grades, planner=True)
    assert cards["semantic"] == (["B", "C"], 2 / 3, 1)
    assert cards["hybrid"] == cards["semantic"]
    assert cards["baseline"] == (["C"], 1 / 3, pytest.approx(1 / (3 + 1 / log2(3))))
    limited = compare(result, grades, planner=True, exclude=("B",))
    assert all(values == (["C"], 1 / 3, 1) for values in limited.values())
    result["rankings"]["hybrid"] = rows
    with pytest.raises(ValueError, match="hybrid"):
        compare(result, grades, planner=True)


def test_refuse_offline_or_mismatched_rankings():
    result = {
        "estimates": {"A": {"status": "within"}},
        "rankings": {"semantic": None, "baseline": []},
    }
    with pytest.raises(RuntimeError, match="offline"):
        compare(result, {"A": 2}, planner=True)
    with pytest.raises(ValueError, match="grade"):
        compare(result, {"A": 3}, planner=False)
    result["rankings"]["semantic"] = [{"id": "A"}, {"id": "A"}]
    with pytest.raises(ValueError, match="exactly once"):
        compare(result, {"A": 2}, planner=False)
