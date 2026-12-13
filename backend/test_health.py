from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError

from main import app, engine

client = TestClient(app)


def test_health_runs_query():
    with patch("main.engine", create_engine("sqlite://")):
        response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"api": "ok", "database": "ok"}


def test_database_failure_keeps_api_reachable_without_exposing_errors():
    error = OperationalError(None, None, Exception("private connection details"))
    with patch.object(engine, "connect", side_effect=error):
        response = client.get("/api/health")
    assert response.status_code == 503
    assert response.json() == {"api": "ok", "database": "unavailable"}
