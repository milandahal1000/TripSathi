"""Tests for the database-backed health endpoint."""

from __future__ import annotations

from typing import NoReturn

import pytest
from fastapi import HTTPException
from sqlalchemy.exc import SQLAlchemyError

from app.api.v1 import health
from app.main import app


class HealthyConnection:
    """Minimal context manager that accepts the health query."""

    def __enter__(self) -> HealthyConnection:
        return self

    def __exit__(self, *_args: object) -> None:
        return None

    def execute(self, _statement: object) -> None:
        return None


def _healthy_connection() -> HealthyConnection:
    return HealthyConnection()


def _unavailable_connection() -> NoReturn:
    raise SQLAlchemyError("private database detail")


def test_health_reports_database_available(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(health.engine, "connect", _healthy_connection)

    response = health.health_check()

    assert response == {"status": "healthy", "database": "available"}


def test_health_hides_database_error_details(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(health.engine, "connect", _unavailable_connection)

    with pytest.raises(HTTPException) as error:
        health.health_check()

    assert error.value.status_code == 503
    assert error.value.detail == {"status": "unhealthy", "database": "unavailable"}
    assert "private database detail" not in str(error.value.detail)


def test_health_endpoint_is_registered() -> None:
    assert "/api/v1/health" in app.openapi()["paths"]
