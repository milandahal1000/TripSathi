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
        {"role": "admin"},
        {"is_admin": True},
    ],
)
def test_invalid_registration_never_returns_input(invalid, caplog):
    data = {
        "name": "Test",
        "email": "qa@example.com",
        "password": "Private example!2",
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


def test_frontend_proxy_keeps_origin_check_and_secure_cookies(monkeypatch):
    monkeypatch.setattr(auth, "PUBLIC_ORIGIN", "https://planner.example")
    monkeypatch.setattr(auth, "GOOGLE_ID", "example")
    route = "/api/auth/google/start"
    response = client.post(route, headers={"Origin": "https://planner.example"})
    assert response.status_code == 200
    assert "Secure" in response.headers["set-cookie"]
    assert client.post(route, headers={"Origin": "http://testserver"}).status_code == 403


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


@pytest.mark.parametrize(
    "password",
    [
        "Aa1!xyz",  # seven characters
        "abcdef1!",
        "ABCDEF1!",
        "Abcdefg!",
        "Abcdefg1",
        "Abcdef1 ",
        "Aa1!" + "x" * 125,
    ],
)
def test_new_password_rules_reject_on_both_routes(password):
    registration = {"name": "Test", "email": "qa@example.com", "password": password}
    with patch.object(app.state.engine, "begin") as begin:
        for route, data in (
            ("register", registration),
            ("password", {"new_password": password}),
        ):
            result = client.post("/api/auth/" + route, json=data)
            assert result.status_code == 422
            assert result.json() == {"detail": auth.PASSWORD_HINT}
        begin.assert_not_called()


@pytest.mark.parametrize("password", ["Abcdef1!", "Aa1_" + "x" * 124, "Éclair१€"])
def test_new_password_rules_accept_valid_boundaries(password):
    auth.Registration(name="Test", email="qa@example.com", password=password)
    auth.ChangePassword(new_password=password)
