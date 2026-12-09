"""Tests that database failures return a generic service error."""

import json

from sqlalchemy.exc import SQLAlchemyError

from app.main import app


def test_database_exception_handler_hides_driver_details() -> None:
    error = SQLAlchemyError("password=private-value")
    handler = app.exception_handlers[SQLAlchemyError]
    response = handler(None, error)  # type: ignore[operator]

    assert response.status_code == 503
    assert json.loads(response.body) == {"detail": "Database unavailable."}
    assert "private-value" not in response.body.decode()
