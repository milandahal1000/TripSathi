"""Traveler input and evidence returned by the recommendation service."""

from decimal import Decimal
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

Money = Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=2)]
Season = Literal["dry", "monsoon", "post-monsoon", "winter"]


class TravelerProfile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    budget_min_npr: Money
    budget_max_npr: Money
    trip_days: int = Field(gt=0, le=32767, strict=True)
    travel_month: int | None = Field(default=None, ge=1, le=12, strict=True)
    interests: list[Annotated[str, Field(max_length=80)]] = Field(max_length=50)

    @field_validator("interests")
    @classmethod
    def clean_interests(cls, values: list[str]) -> list[str]:
        return [value.strip().casefold() for value in values if value.strip()]

    @model_validator(mode="after")
    def ordered_budget(self) -> Self:
        if self.budget_min_npr > self.budget_max_npr:
            raise ValueError("Minimum budget cannot exceed maximum budget")
        return self


class TagContribution(BaseModel):
    tag: str
    contribution: float


class RecommendedDestination(BaseModel):
    your_rating: int | None = None
    destination_id: str
    name: str
    score: float
    estimated_trip_cost_npr: Decimal
    estimated_daily_cost_npr: Decimal
    cost_assumption: str | None
    within_original_budget: bool
    over_budget_npr: Decimal
    suitability: Literal["suitable", "not_evaluated"]
    month_source: str | None
    matched_tags: list[str]
    contributions: list[TagContribution]
    score_note: str | None


class RecommendationResult(BaseModel):
    catalog_fingerprint: str
    travel_month: int | None
    season: Season | None
    original_cap_npr: Decimal
    effective_cap_npr: Decimal
    budget_relaxed: bool
    active_destinations: int
    candidates_before_budget: int
    destinations_with_cost_and_suitable_month: int | None
    results: list[RecommendedDestination]
