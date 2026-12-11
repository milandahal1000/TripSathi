"""Filter using sourced month data and trip costs, then score eligible destinations."""

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import ROUND_FLOOR, Decimal

import numpy as np
from sklearn.preprocessing import normalize

from app.schemas.recommendations import (
    RecommendationResult,
    RecommendedDestination,
    Season,
    TagContribution,
    TravelerProfile,
)
from app.services.recommendations.index import (
    DestinationIndex,
    fingerprint,
    normalized_tags,
)


@dataclass(frozen=True)
class CatalogRecord:
    id: str
    name: str
    tags: list[str]
    daily_cost: Decimal | None
    suitability: str | None = None
    month_source: str | None = None
    cost_assumption: str | None = None


class StaleIndexError(ValueError):
    """The index and active catalog came from different snapshots."""


def season_for(month: int) -> Season:
    if 3 <= month <= 5:
        return "dry"
    if 6 <= month <= 9:
        return "monsoon"
    if 10 <= month <= 11:
        return "post-monsoon"
    return "winter"


def recommend(
    index: DestinationIndex, records: Sequence[CatalogRecord], profile: TravelerProfile
) -> RecommendationResult:
    snapshot = fingerprint({item.id: item.tags for item in records})
    if snapshot != index.catalog_fingerprint:
        raise StaleIndexError("Destination tags or active IDs have changed")

    original = profile.budget_max_npr
    month = profile.travel_month
    costs = {
        item.id: item.daily_cost * profile.trip_days
        for item in records
        if item.daily_cost is not None
        and (
            month is None
            or (item.suitability == "suitable" and (item.month_source or "").strip())
        )
    }
    relaxed = sum(cost <= original for cost in costs.values()) < 3
    # A cap in paisa can never round up beyond the allowed 20% increase.
    cap = (
        (original * Decimal("1.20")).quantize(Decimal("0.01"), rounding=ROUND_FLOOR)
        if relaxed
        else original
    )
    eligible = [item for item in records if item.id in costs and costs[item.id] <= cap]
    counts = Counter(profile.interests)
    user = np.array([counts[tag] for tag in index.vocabulary], dtype=float)
    has_profile = bool(user.any())
    if has_profile:
        user = normalize(user.reshape(1, -1))[0]

    results = []
    for item in eligible:
        weights = np.array(index.weights[item.id])
        # Products of unit-vector coordinates sum to cosine and explain that score.
        has_weights = bool(weights.any())
        terms = normalize(weights.reshape(1, -1))[0] * user if has_weights else weights
        contributions = [
            TagContribution(tag=tag, contribution=value)
            for tag, value in zip(index.vocabulary, terms, strict=True)
            if value > 0
        ]
        contributions.sort(key=lambda entry: (-entry.contribution, entry.tag))
        note = None
        if not has_profile:
            note = "No selected interests are in the indexed vocabulary."
        elif not has_weights:
            note = "This destination has no tags with positive TF-IDF weight."
        elif not contributions:
            note = "No selected interest contributes to this destination’s score."
        results.append(
            RecommendedDestination(
                destination_id=item.id,
                name=item.name,
                score=float(terms.sum()),
                estimated_trip_cost_npr=costs[item.id],
                estimated_daily_cost_npr=item.daily_cost,
                cost_assumption=item.cost_assumption,
                within_original_budget=costs[item.id] <= original,
                over_budget_npr=max(Decimal(0), costs[item.id] - original),
                suitability="not_evaluated" if month is None else "suitable",
                month_source=item.month_source if month is not None else None,
                matched_tags=sorted(counts.keys() & set(normalized_tags(item.tags))),
                contributions=contributions,
                score_note=note,
            )
        )
    results.sort(key=lambda result: (-result.score, result.destination_id))
    return RecommendationResult(
        catalog_fingerprint=snapshot,
        season=season_for(month) if month is not None else None,
        travel_month=month,
        original_cap_npr=original,
        effective_cap_npr=cap,
        budget_relaxed=relaxed,
        active_destinations=len(records),
        candidates_before_budget=len(costs),
        destinations_with_cost_and_suitable_month=len(costs)
        if month is not None
        else None,
        results=results,
    )


def baseline_order(result: RecommendationResult) -> list[str]:
    """Compare tag overlap on exactly the candidates admitted by the hard filters."""
    ordered = sorted(
        result.results, key=lambda item: (-len(item.matched_tags), item.destination_id)
    )
    return [item.destination_id for item in ordered]
