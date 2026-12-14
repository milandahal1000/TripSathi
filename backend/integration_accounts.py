"""Test against the migrated app role. All account changes roll back."""

import json
import time
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from google.auth import crypt, jwt
from sqlalchemy import select

import auth
from accounts import accounts, sessions
from main import app, engine


@pytest.fixture
def store(monkeypatch):
    auth.attempts.cache_clear()
    monkeypatch.setattr(auth, "GOOGLE_ID", "test-client")
    with engine.connect() as connection:
        transaction = connection.begin()

        @contextmanager
        def begin():
            with connection.begin_nested():
                yield connection

        monkeypatch.setattr(app.state, "engine", SimpleNamespace(begin=begin))
        try:
            yield connection
        finally:
            transaction.rollback()


@pytest.fixture
def client(store):
    return TestClient(
        app, base_url="https://tripsathi.example", headers={"X-TripSathi": "1"}
    )


@pytest.fixture
def traveler():
    return {"name": "Sima", "email": f"{uuid4()}@example.com", "password": str(uuid4())}


def test_registration_login_and_logout(client, store, traveler, caplog):
    response = client.post("/api/auth/register", json=traveler)
    assert response.status_code == 201
    user = {"name": traveler["name"], "email": traveler["email"], "google": False}
    assert response.json() == user
    cookie = response.headers["set-cookie"]
    assert all(
        flag in cookie
        for flag in ("HttpOnly", "Secure", "SameSite=lax", "Max-Age=604800")
    )
    secret = client.cookies[auth.SESSION]
    saved = store.execute(
        select(accounts).where(accounts.c.email == user["email"])
    ).one()
    assert saved.password_hash.startswith("$argon2id$")
    assert store.scalar(
        select(sessions.c.digest).where(sessions.c.account_id == saved.id)
    ) == auth.digest(secret)
    state = client.get("/api/auth/session")
    assert state.json()["user"] == user and state.headers["cache-control"] == "no-store"
    assert (
        client.post(
            "/api/auth/register", json={**traveler, "email": user["email"].upper()}
        ).status_code
        == 409
    )
    login = {"email": user["email"].upper(), "password": traveler["password"]}
    assert client.post("/api/auth/login", json=login).json() == user
    assert client.cookies[auth.SESSION] != secret
    assert (
        store.scalar(
            select(sessions.c.account_id).where(
                sessions.c.digest == auth.digest(secret)
            )
        )
        is None
    )
    assert client.post("/api/auth/logout").status_code == 200
    assert auth.SESSION not in client.cookies
    assert client.get("/api/auth/session").json()["user"] is None
    assert (
        store.scalar(select(sessions.c.digest).where(sessions.c.account_id == saved.id))
        is None
    )
    wrong = client.post("/api/auth/login", json={**login, "password": str(uuid4())})
    unknown = client.post(
        "/api/auth/login", json={**login, "email": f"{uuid4()}@example.com"}
    )
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()
    assert client.post("/api/auth/login", json=login).json() == user
    assert traveler["password"] not in response.text + caplog.text
    assert secret not in state.text + caplog.text


@pytest.fixture
def signed_credential(client, traveler, monkeypatch):
    # Only substitute the public-key HTTP response. Run Google's real verifier.
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public = key.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
    )
    certs = json.dumps({"test-key": public.decode()}).encode()
    monkeypatch.setattr(
        auth,
        "GoogleRequest",
        lambda: lambda *args, **kwargs: SimpleNamespace(status=200, data=certs),
    )
    config = client.post("/api/auth/google/start").json()
    now = int(time.time())
    claims = {
        "sub": str(uuid4()),
        "name": traveler["name"],
        "email": traveler["email"],
        "email_verified": True,
        "iss": "https://accounts.google.com",
        "aud": config["client_id"],
        "nonce": config["nonce"],
        "iat": now,
        "exp": now + 600,
    }

    def sign(**overrides):
        return jwt.encode(
            crypt.RSASigner(key, "test-key"), {**claims, **overrides}
        ).decode()

    return sign


def test_google_register_and_return(client, signed_credential, traveler):
    def google(**overrides):
        return client.post(
            "/api/auth/google", json={"credential": signed_credential(**overrides)}
        )

    invalid_signature = signed_credential().rsplit(".", 1)[0] + ".AAAA"
    assert (
        client.post(
            "/api/auth/google", json={"credential": invalid_signature}
        ).status_code
        == 401
    )
    for invalid in (
        {"aud": "other"},
        {"iss": "other"},
        {"exp": 0},
        {"email_verified": False},
        {"sub": ""},
        {"nonce": "other"},
    ):
        assert google(**invalid).status_code == 401
    assert client.get("/api/auth/session").json()["user"] is None
    user = google().json()
    assert user == {
        "name": traveler["name"],
        "email": traveler["email"],
        "google": True,
    }
    assert client.post("/api/auth/logout").is_success
    assert google(email="changed@example.com").json() == user
    assert client.get("/api/auth/session").json()["user"] == user
    assert client.post("/api/auth/register", json=traveler).status_code == 409
    assert (
        client.post(
            "/api/auth/login",
            json={"email": traveler["email"], "password": traveler["password"]},
        ).status_code
        == 401
    )


def test_matching_email_needs_explicit_authenticated_link(
    client, signed_credential, traveler
):
    assert client.post("/api/auth/register", json=traveler).is_success
    assert client.post("/api/auth/logout").is_success
    credential = signed_credential()
    assert (
        client.post("/api/auth/google", json={"credential": credential}).status_code
        == 409
    )
    link = {"credential": credential, "link": True}
    assert client.post("/api/auth/google", json=link).status_code == 409
    login = {"email": traveler["email"], "password": traveler["password"]}
    assert client.post("/api/auth/login", json=login).is_success
    wrong = signed_credential(email="other@example.com")
    assert (
        client.post("/api/auth/google", json={**link, "credential": wrong}).status_code
        == 409
    )
    assert client.post("/api/auth/google", json=link).json()["google"]
    assert client.post("/api/auth/logout").is_success
    assert (
        client.post(
            "/api/auth/google", json={"credential": signed_credential()}
        ).json()["email"]
        == traveler["email"]
    )


def test_expired_session_does_not_restore_user(client, store, traveler):
    assert client.post("/api/auth/register", json=traveler).is_success
    account_id = store.scalar(
        select(accounts.c.id).where(accounts.c.email == traveler["email"])
    )
    token = str(uuid4())
    store.execute(
        sessions.insert().values(
            digest=auth.digest(token),
            account_id=account_id,
            expires_at=datetime.now(UTC) - timedelta(seconds=1),
        )
    )
    client.cookies.clear()
    client.cookies.set(auth.SESSION, token)
    assert client.get("/api/auth/session").json()["user"] is None
