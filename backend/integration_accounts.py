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
    return {
        "name": "Sima",
        "email": f"{uuid4()}@example.com",
        "password": "Aq7!" + uuid4().hex[:4],
    }


def test_registration_login_and_logout(client, store, traveler, caplog):
    response = client.post("/api/auth/register", json=traveler)
    assert response.status_code == 201
    user = {
        "name": traveler["name"],
        "email": traveler["email"],
        "google": False,
        "has_password": True,
        "role": "traveler",
        "is_admin": False,
    }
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
    assert state.json()["role"] == "traveler"
    assert state.json()["account_id"] == str(saved.id)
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
        "has_password": False,
        "role": "traveler",
        "is_admin": False,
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


def second_browser():
    return TestClient(
        app, base_url="https://tripsathi.example", headers={"X-TripSathi": "1"}
    )


def test_profile_changes_require_owner_and_preserve_other_accounts(client, traveler):
    other = second_browser()
    other_email = f"{uuid4()}@example.com"
    assert other.post(
        "/api/auth/register", json={**traveler, "email": other_email}
    ).is_success
    data = {"name": "New name", "email": traveler["email"]}
    assert client.post("/api/auth/profile", json=data).status_code == 401
    assert client.post("/api/auth/register", json=traveler).is_success
    owner = client.get("/api/auth/session").json()["account_id"]
    assert owner and other.get("/api/auth/session").json()["account_id"] != owner
    assert (
        client.post("/api/auth/profile", json={**data, "id": str(uuid4())}).status_code
        == 422
    )
    assert (
        client.post("/api/auth/profile", json={**data, "name": "   "}).status_code
        == 422
    )
    assert client.post("/api/auth/profile", json=data).json()["name"] == "New name"
    data.update(email=other_email)
    assert client.post("/api/auth/profile", json=data).status_code == 403
    data.update(current_password=traveler["password"])
    assert client.post("/api/auth/profile", json=data).status_code == 409
    assert other.get("/api/auth/session").json()["user"]["name"] == traveler["name"]
    login = {"email": traveler["email"], "password": traveler["password"]}
    peer = second_browser()
    assert peer.post("/api/auth/login", json=login).is_success
    data.update(email=f"{uuid4()}@EXAMPLE.COM")
    updated = client.post("/api/auth/profile", json=data).json()
    assert updated["email"] == data["email"].lower()
    assert client.get("/api/auth/session").json()["account_id"] == owner
    assert peer.get("/api/auth/session").json()["account_id"] is None
    assert peer.get("/api/auth/session").json()["user"] is None
    assert client.get("/api/auth/session").json()["user"] == updated
    assert peer.post("/api/auth/login", json=login).status_code == 401
    assert (
        peer.post("/api/auth/login", json={**login, "email": data["email"]}).json()
        == updated
    )


def test_password_replaces_sessions_and_credentials(client, traveler, caplog):
    peer = second_browser()
    login = {"email": traveler["email"], "password": traveler["password"]}
    change = {
        "current_password": traveler["password"],
        "new_password": "Bs8#" + uuid4().hex[:4],
    }
    assert client.post("/api/auth/password", json=change).status_code == 401
    assert client.post("/api/auth/register", json=traveler).is_success
    assert peer.post("/api/auth/login", json=login).is_success
    initial = client.cookies[auth.SESSION]
    for invalid, status in [
        ({"current_password": "incorrect"}, 403),
        ({"new_password": "short"}, 422),
        ({"new_password": traveler["password"]}, 422),
        ({"new_password": " " * 16}, 422),
    ]:
        rejected = client.post("/api/auth/password", json={**change, **invalid})
        assert rejected.status_code == status
        assert change["current_password"] not in rejected.text
    assert peer.get("/api/auth/session").json()["user"]
    result = client.post("/api/auth/password", json=change)
    assert result.is_success
    assert all(secret not in result.text + caplog.text for secret in change.values())
    assert client.cookies[auth.SESSION] != initial
    assert peer.get("/api/auth/session").json()["user"] is None
    assert peer.post("/api/auth/login", json=login).status_code == 401
    assert peer.post(
        "/api/auth/login", json={**login, "password": change["new_password"]}
    ).is_success


def test_delete_is_confirmed_and_cascades_only_for_owner(client, store, traveler):
    peer = second_browser()
    another = second_browser()
    data = {"current_password": traveler["password"], "confirm": "delete"}
    assert client.post("/api/auth/delete", json=data).status_code == 401
    assert client.post("/api/auth/register", json=traveler).is_success
    login = {"email": traveler["email"], "password": traveler["password"]}
    assert peer.post("/api/auth/login", json=login).is_success
    other_email = f"{uuid4()}@example.com"
    assert another.post(
        "/api/auth/register", json={**traveler, "email": other_email}
    ).is_success
    owner = store.scalar(
        select(accounts.c.id).where(accounts.c.email == traveler["email"])
    )
    assert (
        client.post(
            "/api/auth/delete", json={"current_password": traveler["password"]}
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/auth/delete", json={**data, "current_password": "wrong"}
        ).status_code
        == 403
    )
    assert (
        client.post("/api/auth/delete", json={**data, "email": other_email}).status_code
        == 422
    )
    assert client.post("/api/auth/delete", json=data).json() == {"deleted": True}
    assert auth.SESSION not in client.cookies
    assert peer.get("/api/auth/session").json()["user"] is None
    assert peer.post("/api/auth/login", json=login).status_code == 401
    assert store.scalar(select(accounts.c.id).where(accounts.c.id == owner)) is None
    assert (
        store.scalar(select(sessions.c.digest).where(sessions.c.account_id == owner))
        is None
    )
    assert another.get("/api/auth/session").json()["user"]["email"] == other_email


def test_google_owner_can_edit_and_set_password(client, signed_credential, traveler):
    proof = {"credential": signed_credential()}
    assert client.post("/api/auth/google", json=proof).is_success
    profile = {"name": "Updated", "email": f"{uuid4()}@example.com"}
    assert client.post("/api/auth/profile", json=profile).status_code == 403
    assert (
        client.post("/api/auth/profile", json={**profile, **proof}).json()["email"]
        == profile["email"]
    )
    password = {"new_password": traveler["password"]}
    assert (
        client.post(
            "/api/auth/password",
            json={**password, "credential": signed_credential(sub="other")},
        ).status_code
        == 403
    )
    assert client.post("/api/auth/password", json={**password, **proof}).json()[
        "has_password"
    ]
    assert client.post("/api/auth/logout").is_success
    login = {"email": profile["email"], "password": traveler["password"]}
    assert client.post("/api/auth/login", json=login).json()["google"]
    assert client.post("/api/auth/logout").is_success
    assert client.post("/api/auth/google", json=proof).json()["name"] == "Updated"


def test_google_deletion_requires_recent_matching_identity(client, signed_credential):
    token = signed_credential()
    assert client.post("/api/auth/google", json={"credential": token}).is_success
    for invalid in (
        signed_credential(sub="different"),
        signed_credential(iat=int(time.time()) - 600),
    ):
        response = client.post(
            "/api/auth/delete", json={"credential": invalid, "confirm": "delete"}
        )
        assert response.status_code == 403
    assert client.post(
        "/api/auth/delete",
        json={"credential": signed_credential(), "confirm": "delete"},
    ).is_success
    assert client.get("/api/auth/session").json()["user"] is None


def test_existing_password_still_works_for_login_and_change(client, store, traveler):
    old_password = "previous passphrase"
    store.execute(
        accounts.insert().values(
            id=uuid4(),
            name=traveler["name"],
            email=traveler["email"],
            password_hash=auth.PASSWORDS.hash(old_password),
        )
    )
    login = {"email": traveler["email"], "password": old_password}
    assert client.post("/api/auth/login", json=login).is_success
    assert client.post(
        "/api/auth/password",
        json={"current_password": old_password, "new_password": traveler["password"]},
    ).is_success


def test_saved_trip_is_private_and_survives_sign_out(client, traveler, store):
    from accounts import saved_trips

    url = "/api/auth/trips"
    trip = {
        "origin": "Kathmandu",
        "days": 3,
        "party_size": 4,
        "budget_npr": 60000,
        "interests": ["wildlife"],
        "preferences": "private text",
        "destination_id": "D02",
        "outbound": "private_car",
    }
    result = client.post("/api/itineraries", json=trip).json()
    path = url + "/" + result["version"]
    assert client.get(url).status_code == 401
    assert client.post(path, json=trip).status_code == 401
    assert client.get(path).status_code == 401
    assert client.delete(path).status_code == 401
    assert client.post("/api/auth/register", json=traveler).status_code == 201
    owner_id = store.scalar(
        select(accounts.c.id).where(accounts.c.email == traveler["email"])
    )
    assert client.get(url).json() == []
    assert client.post(path, json={**trip, "plan": result["plan"]}).status_code == 422
    assert client.post(path, json={**trip, "budget_npr": 5}).status_code == 409
    assert client.post(path, json={**trip, "destination_id": "D10"}).status_code == 422
    assert (
        client.post(
            path, json=trip, headers={"Origin": "https://other.example"}
        ).status_code
        == 403
    )
    for _ in range(2):
        assert client.post(path, json=trip).status_code == 200
    assert client.post("/api/auth/logout").is_success
    other = {**traveler, "email": f"{uuid4()}@example.com"}
    assert client.post("/api/auth/register", json=other).status_code == 201
    assert client.get(url).json() == []
    assert client.get(path).status_code == client.delete(path).status_code == 404
    assert client.post("/api/auth/logout").is_success
    login = {k: traveler[k] for k in ("email", "password")}
    assert client.post("/api/auth/login", json=login).is_success
    listing = client.get(url)
    assert listing.headers["cache-control"] == "no-store"
    assert [t["version"] for t in listing.json()] == [result["version"]]
    detail = client.get(path)
    assert "private text" not in detail.text
    assert detail.headers["cache-control"] == "no-store"
    for field in ("days", "charges", "summary", "car"):
        assert detail.json()["plan"][field] == result["plan"][field]
    assert client.delete(path).is_success
    assert client.get(url).json() == []
    assert client.post(path, json=trip).is_success
    assert client.post(
        "/api/auth/delete",
        json={"confirm": "delete", "current_password": traveler["password"]},
    ).is_success
    assert not store.scalar(
        select(saved_trips.c.version).where(saved_trips.c.account_id == owner_id)
    )


def test_saved_versions_keep_original_catalog_details(client, traveler, store):
    from catalog import destinations

    trip = {
        "origin": "Kathmandu",
        "days": 3,
        "party_size": 2,
        "budget_npr": 60000,
        "interests": ["nature"],
        "destination_id": "D02",
    }
    assert client.post("/api/auth/register", json=traveler).is_success
    url = "/api/auth/trips"
    original = client.post("/api/itineraries", json=trip).json()
    path = url + "/" + original["version"]
    assert client.post(path, json=trip).is_success
    revised = {**trip, "early_buses": True}
    version = client.post("/api/itineraries", json=revised).json()["version"]
    assert client.post(url + "/" + version, json=revised).is_success
    listing = client.get(url).json()
    assert len(listing) == 2
    assert all(row["destination_id"] == "D02" for row in listing)
    store.execute(
        destinations.update()
        .where(destinations.c.id == "D02")
        .values(name="Updated destination")
    )
    assert client.post(path, json=trip).status_code == 409
    assert client.get(path).json()["destination"] == original["destination"]
    assert client.delete(path).is_success
    assert client.get(url + "/" + version).is_success
