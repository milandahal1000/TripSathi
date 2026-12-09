"""Tests for the public destination catalog query contract."""

from datetime import UTC, datetime

import pytest
from fastapi import HTTPException
from sqlalchemy.dialects import postgresql

from app.api.v1.destinations import browse_destinations, destination_detail
from app.main import app
from app.models import Destination
from app.schemas import DestinationRead
from app.services.destinations.catalog import (
    destination_count_statement,
    destination_list_statement,
)


def _sql(statement: object) -> str:
    return str(
        statement.compile(
            dialect=postgresql.dialect(), compile_kwargs={"literal_binds": True}
        )
    )


def test_list_query_filters_active_records_and_orders_pagination() -> None:
    statement = destination_list_statement(
        query="Ilam",
        province="Koshi",
        tag="Nature",
        budget_tier="Low",
        page=2,
        page_size=10,
    )
    sql = _sql(statement)

    assert "destinations.is_active IS true" in sql
    assert "ILIKE" in sql
    assert "Ilam" in sql
    assert "lower(destinations.province) = 'koshi'" in sql
    assert "destinations.tags @> ARRAY['nature']" in sql
    assert "lower(destinations.daily_budget_tier) = 'low'" in sql
    assert "ORDER BY destinations.name_en ASC, destinations.id ASC" in sql
    assert "LIMIT 10 OFFSET 10" in sql


def test_list_query_escapes_search_wildcards() -> None:
    statement = destination_list_statement(query="100%_safe")
    compiled = statement.compile(dialect=postgresql.dialect())

    assert "%100\\%\\_safe%" in compiled.params.values()


def test_count_query_uses_same_filters_without_page_limit() -> None:
    sql = _sql(destination_count_statement(province="Koshi", tag="Nature"))

    assert "destinations.is_active IS true" in sql
    assert "lower(destinations.province) = 'koshi'" in sql
    assert "destinations.tags @> ARRAY['nature']" in sql
    assert "LIMIT" not in sql


class DestinationLookup:
    def __init__(self, destination: Destination | None) -> None:
        self.destination = destination

    def scalar(self, _statement: object) -> Destination | None:
        return self.destination


class ScalarList:
    def __init__(self, values: list[Destination]) -> None:
        self.values = values

    def all(self) -> list[Destination]:
        return self.values


class DestinationPageSession:
    def __init__(self, items: list[Destination], total: int) -> None:
        self.items = items
        self.total = total

    def scalars(self, _statement: object) -> ScalarList:
        return ScalarList(self.items)

    def scalar(self, _statement: object) -> int:
        return self.total


def test_browse_response_reports_page_metadata() -> None:
    item = Destination(
        id="D001",
        name_en="Ilam Tea Gardens",
        data_status="approximate",
        tags=["nature"],
        verified_fields=[],
        is_active=True,
        updated_at=datetime(2026, 12, 9, tzinfo=UTC),
    )

    response = browse_destinations(
        DestinationPageSession([item], total=21),  # type: ignore[arg-type]
        q=None,
        province=None,
        tag=None,
        budget_tier=None,
        page=2,
        page_size=10,
    )

    assert response.total == 21
    assert response.page == 2
    assert response.page_size == 10
    assert response.total_pages == 3
    assert response.items[0].id == "D001"


def test_detail_hides_inactive_or_missing_destinations() -> None:
    with pytest.raises(HTTPException) as error:
        destination_detail("D404", DestinationLookup(None))  # type: ignore[arg-type]

    assert error.value.status_code == 404
    assert error.value.detail == "Destination not found."


def test_destination_response_preserves_unknown_cost_as_null() -> None:
    item = Destination(
        id="D001",
        name_en="Ilam Tea Gardens",
        data_status="approximate",
        tags=["nature"],
        verified_fields=[],
        is_active=True,
        updated_at=datetime(2026, 12, 9, tzinfo=UTC),
    )
    response = DestinationRead.model_validate(item)

    assert response.estimated_daily_cost_npr is None
    assert response.visit_duration_minutes is None


def test_catalog_routes_are_registered_in_openapi() -> None:
    paths = app.openapi()["paths"]

    assert "/api/v1/destinations" in paths
    assert "/api/v1/destinations/{destination_id}" in paths
