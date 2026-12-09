"""Administrator input models for the destination catalog."""

from datetime import date
from decimal import Decimal
from typing import Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

DataStatus = Literal["verified", "partly_verified", "approximate", "unknown"]
BudgetTier = Literal["Low", "Medium", "High"]


def _normalize_list(values: list[str] | None) -> list[str] | None:
    if values is None:
        return None
    normalized = {value.strip().casefold() for value in values if value.strip()}
    if any(len(value) > 80 for value in normalized):
        raise ValueError("Tag values cannot exceed 80 characters")
    return sorted(normalized)


def _validate_source_url(value: str | None) -> str | None:
    if value is None:
        return None
    parsed = urlsplit(value.strip())
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("Source URL must use http or https")
    return value.strip()


class DestinationCreate(BaseModel):
    """Validated destination fields accepted by administrators."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1, max_length=20)
    name_en: str = Field(min_length=1, max_length=200)
    name_ne: str | None = Field(default=None, max_length=200)
    description: str | None = None
    region: str | None = Field(default=None, max_length=120)
    district: str | None = Field(default=None, max_length=120)
    province: str | None = Field(default=None, max_length=120)
    latitude: Decimal | None = Field(
        default=None, ge=-90, le=90, max_digits=9, decimal_places=6
    )
    longitude: Decimal | None = Field(
        default=None, ge=-180, le=180, max_digits=9, decimal_places=6
    )
    altitude_m: int | None = Field(default=None, ge=-2147483648, le=2147483647)
    location: str | None = Field(default=None, max_length=255)
    category: str | None = Field(default=None, max_length=100)
    tags: list[str] = Field(default_factory=list, max_length=50)
    difficulty: str | None = Field(default=None, max_length=40)
    estimated_daily_cost_npr: Decimal | None = Field(
        default=None, ge=0, max_digits=12, decimal_places=2
    )
    visit_duration_minutes: int | None = Field(default=None, gt=0)
    typical_stay_days: int | None = Field(default=None, gt=0, le=32767)
    daily_budget_tier: BudgetTier | None = None
    nearest_transport_hub: str | None = Field(default=None, max_length=200)
    travel_from_kathmandu: str | None = None
    source_reference: str | None = None
    source_url: str | None = None
    source_retrieved_at: date | None = None
    source_license: str | None = None
    cost_assumption: str | None = None
    data_status: DataStatus = "unknown"
    verified_fields: list[str] = Field(default_factory=list, max_length=50)
    notes: str | None = None

    @field_validator("id", "name_en", mode="before")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("This field cannot be blank")
        return value.strip()

    @field_validator("tags", "verified_fields")
    @classmethod
    def normalize_list_fields(cls, values: list[str]) -> list[str]:
        return _normalize_list(values) or []

    @field_validator("source_url")
    @classmethod
    def require_safe_source_url(cls, value: str | None) -> str | None:
        return _validate_source_url(value)


class DestinationUpdate(BaseModel):
    """Partial destination update; deletion remains a separate soft-delete action."""

    model_config = ConfigDict(extra="forbid")

    name_en: str | None = Field(default=None, min_length=1, max_length=200)
    name_ne: str | None = Field(default=None, max_length=200)
    description: str | None = None
    region: str | None = Field(default=None, max_length=120)
    district: str | None = Field(default=None, max_length=120)
    province: str | None = Field(default=None, max_length=120)
    latitude: Decimal | None = Field(
        default=None, ge=-90, le=90, max_digits=9, decimal_places=6
    )
    longitude: Decimal | None = Field(
        default=None, ge=-180, le=180, max_digits=9, decimal_places=6
    )
    altitude_m: int | None = Field(default=None, ge=-2147483648, le=2147483647)
    location: str | None = Field(default=None, max_length=255)
    category: str | None = Field(default=None, max_length=100)
    tags: list[str] | None = Field(default=None, max_length=50)
    difficulty: str | None = Field(default=None, max_length=40)
    estimated_daily_cost_npr: Decimal | None = Field(
        default=None, ge=0, max_digits=12, decimal_places=2
    )
    visit_duration_minutes: int | None = Field(default=None, gt=0)
    typical_stay_days: int | None = Field(default=None, gt=0, le=32767)
    daily_budget_tier: BudgetTier | None = None
    nearest_transport_hub: str | None = Field(default=None, max_length=200)
    travel_from_kathmandu: str | None = None
    source_reference: str | None = None
    source_url: str | None = None
    source_retrieved_at: date | None = None
    source_license: str | None = None
    cost_assumption: str | None = None
    data_status: DataStatus | None = None
    verified_fields: list[str] | None = Field(default=None, max_length=50)
    notes: str | None = None

    @field_validator("name_en")
    @classmethod
    def strip_name(cls, value: str | None) -> str | None:
        if value is None:
            raise ValueError("Name cannot be null")
        if not value.strip():
            raise ValueError("Name cannot be blank")
        return value.strip()

    @field_validator("tags", "verified_fields")
    @classmethod
    def normalize_list_fields(cls, values: list[str] | None) -> list[str] | None:
        return _normalize_list(values)

    @field_validator("data_status")
    @classmethod
    def require_non_null_data_status(cls, value: DataStatus | None) -> DataStatus:
        if value is None:
            raise ValueError("Data status cannot be null")
        return value

    @field_validator("source_url")
    @classmethod
    def require_safe_source_url(cls, value: str | None) -> str | None:
        return _validate_source_url(value)

    @field_validator("tags", "verified_fields")
    @classmethod
    def require_non_null_list_fields(cls, values: list[str] | None) -> list[str] | None:
        if values is None:
            raise ValueError("This field cannot be null")
        return values

    @model_validator(mode="after")
    def require_update_fields(self) -> "DestinationUpdate":
        if not self.model_fields_set:
            raise ValueError("At least one field must be supplied")
        return self
