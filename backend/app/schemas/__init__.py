"""Pydantic request and response schemas."""

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class DestinationRead(BaseModel):
    """Public destination data, including provenance and uncertainty metadata."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    name_en: str
    name_ne: str | None
    description: str | None
    region: str | None
    district: str | None
    province: str | None
    latitude: Decimal | None
    longitude: Decimal | None
    altitude_m: int | None
    location: str | None
    category: str | None
    tags: list[str]
    difficulty: str | None
    estimated_daily_cost_npr: Decimal | None
    visit_duration_minutes: int | None
    typical_stay_days: int | None
    daily_budget_tier: str | None
    nearest_transport_hub: str | None
    travel_from_kathmandu: str | None
    source_reference: str | None
    source_url: str | None
    source_retrieved_at: date | None
    source_license: str | None
    cost_assumption: str | None
    data_status: str
    verified_fields: list[str]
    notes: str | None
    is_active: bool
    updated_at: datetime
    planning_months: list[int] | None = None


class DestinationPage(BaseModel):
    """A deterministic page of active destinations."""

    items: list[DestinationRead]
    total: int
    page: int
    page_size: int
    total_pages: int
