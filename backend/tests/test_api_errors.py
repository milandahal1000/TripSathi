"""Tests for error responses that could expose sensitive details."""

import asyncio
import json

import pytest
from fastapi import Request
from fastapi.exceptions import RequestValidationError
from sqlalchemy.exc import SQLAlchemyError

from app.main import app


@pytest.mark.parametrize("path", ["/api/v1/auth/register", "/api/v1/auth/login"])
def test_auth_validation_errors_exclude_submitted_credentials(path: str) -> None:
    detail = {
        "loc": ["body", "password"],
        "msg": "Invalid password",
        "type": "value_error",
    }
    error = RequestValidationError([detail | {"input": "sensitive-test-value"}])
    request = Request({"type": "http", "path": path, "headers": []})
    handler = app.exception_handlers[RequestValidationError]
    response = asyncio.run(handler(request, error))
    assert response.status_code == 422
    assert json.loads(response.body) == {"detail": [detail]}


def test_database_exception_handler_hides_driver_details() -> None:
    error = SQLAlchemyError("password=private-value")
    handler = app.exception_handlers[SQLAlchemyError]
    response = handler(None, error)  # type: ignore[operator]

    assert response.status_code == 503
    assert json.loads(response.body) == {"detail": "Database unavailable."}
    assert "private-value" not in response.body.decode()
