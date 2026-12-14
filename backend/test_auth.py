from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

import auth
from main import app

headers = {"X-TripSathi": "1"}
client = TestClient(app, headers=headers)


@pytest.fixture(autouse=True)
def reset_attempts():
    auth.attempts.cache_clear()


@pytest.mark.parametrize(
    "invalid",
    [
        {"email": "not-an-email"},
        {"name": "  "},
        {"password": "too short"},
        {"password": " " * 16},
        {"password": "x" * 129},
        {"google_sub": "unknown"},
    ],
)
def test_invalid_registration_never_returns_input(invalid, caplog):
    data = {
        "name": "Test",
        "email": "qa@example.com",
        "password": "private example",
        **invalid,
    }
    with patch.object(app.state.engine, "begin") as begin:
        response = client.post("/api/auth/register", json=data)
        assert response.status_code == 422
        begin.assert_not_called()
    assert data["password"] not in response.text + caplog.text


@pytest.mark.parametrize(
    "path",
    [
        "login",
        "logout",
        "register",
        "google/start",
        "google",
        "profile",
        "password",
        "delete",
    ],
)
def test_requires_same_origin_requests(path):
    url = "/api/auth/" + path
    assert TestClient(app).post(url, json={}).status_code == 403
    assert (
        client.post(
            url, headers={"Origin": "https://other.example"}, json={}
        ).status_code
        == 403
    )


def test_throttle_does_not_block_session_check():
    for _ in range(15):
        assert client.post("/api/auth/login", json={}).status_code == 422
    response = client.post("/api/auth/login", json={})
    assert response.status_code == 429 and "retry-after" in response.headers
    assert client.get("/api/auth/session").json()["user"] is None


def test_google_requires_configuration_and_browser_challenge(monkeypatch):
    monkeypatch.setattr(auth, "GOOGLE_ID", "")
    assert not client.get("/api/auth/session").json()["google_enabled"]
    assert client.post("/api/auth/google/start").status_code == 503
    monkeypatch.setattr(auth, "GOOGLE_ID", "example")
    with patch.object(auth.id_token, "verify_oauth2_token") as verify:
        response = client.post(
            "/api/auth/google", json={"credential": "not a credential"}
        )
        assert response.status_code == 401
        verify.assert_not_called()


def test_account_errors_are_generic():
    with patch.object(
        app.state.engine,
        "begin",
        side_effect=OperationalError(None, None, Exception("private")),
    ):
        result = client.get("/api/auth/session")
    assert result.status_code == 503 and "private" not in result.text
