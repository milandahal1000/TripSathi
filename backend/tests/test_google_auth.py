"""Tests for Google ID-token verification and account resolution."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import HTTPException, Response
from jwt import PyJWKClientConnectionError
from sqlalchemy.sql import Select

from app.api.v1 import auth as auth_api
from app.core.security import decode_access_token
from app.models import User
from app.schemas.auth import GoogleCredentialRequest
from app.services.auth import google

CLIENT_ID = "tripsathi-web-client"


def _credential(private_key: rsa.RSAPrivateKey, **overrides: object) -> str:
    now = datetime.now(UTC)
    claims: dict[str, object] = {
        "sub": "google-subject-123",
        "email": "milan@gmail.com",
        "email_verified": True,
        "name": "Milan Dahal",
        "aud": CLIENT_ID,
        "iss": "https://accounts.google.com",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=5)).timestamp()),
    }
    claims.update(overrides)
    return jwt.encode(
        claims,
        private_key,
        algorithm="RS256",
        headers={"kid": "test-key"},
    )


def _use_test_key(
    monkeypatch: pytest.MonkeyPatch, public_key: rsa.RSAPublicKey
) -> None:
    monkeypatch.setattr(
        google._google_keys,
        "get_signing_key_from_jwt",
        lambda _credential: SimpleNamespace(key=public_key),
    )


def test_google_credential_checks_signature_and_oidc_claims(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    _use_test_key(monkeypatch, private_key.public_key())
    credential = _credential(private_key)

    claims = google.verify_google_credential(credential, CLIENT_ID)

    assert claims["sub"] == "google-subject-123"
    assert claims["email_verified"] is True


@pytest.mark.parametrize(
    "overrides",
    [
        {"email_verified": False},
        {"email": "not-an-email"},
        {"aud": "another-client"},
        {"aud": [CLIENT_ID, "another-client"]},
        {"azp": "another-client"},
    ],
)
def test_google_credential_rejects_untrusted_claims(
    monkeypatch: pytest.MonkeyPatch, overrides: dict[str, object]
) -> None:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    _use_test_key(monkeypatch, private_key.public_key())

    with pytest.raises(google.InvalidGoogleCredential):
        google.verify_google_credential(
            _credential(private_key, **overrides), CLIENT_ID
        )


def test_google_credential_reports_google_key_service_outage(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail_to_get_key(_credential: str) -> None:
        raise PyJWKClientConnectionError("Google keys are unavailable")

    monkeypatch.setattr(
        google._google_keys, "get_signing_key_from_jwt", fail_to_get_key
    )

    with pytest.raises(google.GoogleKeyServiceUnavailable):
        google.verify_google_credential("credential", CLIENT_ID)


class AccountLookup:
    def __init__(self, users: list[User] | None = None) -> None:
        self.users = users or []
        self.added: User | None = None
        self.committed = False

    def scalar(self, statement: Select[tuple[User]]) -> User | None:
        column = (
            "google_subject"
            if "google_subject" in str(statement.whereclause)
            else "email"
        )
        value = next(iter(statement.compile().params.values()))
        return next(
            (user for user in self.users if getattr(user, column) == value), None
        )

    def add(self, user: User) -> None:
        user.id = 41
        self.added = user
        self.users.append(user)

    def commit(self) -> None:
        self.committed = True

    def rollback(self) -> None:
        self.committed = False


def test_google_subject_creates_passwordless_traveler() -> None:
    db = AccountLookup()
    claims = {
        "sub": "google-subject-123",
        "email": "MILAN@gmail.com",
        "email_verified": True,
        "name": "Milan Dahal",
    }

    user = google.resolve_google_user(db, claims)  # type: ignore[arg-type]

    assert db.added is user
    assert user.id == 41
    assert user.email == "milan@gmail.com"
    assert user.password_hash is None
    assert user.google_subject == "google-subject-123"
    assert user.role == "user"
    assert user.is_active


def test_google_signin_links_existing_account_only_for_authoritative_email() -> None:
    existing = User(
        id=9,
        display_name="Milan",
        email="milan@gmail.com",
        password_hash="existing-hash",
        is_active=True,
    )
    db = AccountLookup([existing])
    claims = {
        "sub": "google-subject-123",
        "email": "milan@gmail.com",
        "email_verified": True,
    }

    assert google.resolve_google_user(db, claims) is existing  # type: ignore[arg-type]
    assert existing.google_subject == "google-subject-123"

    other = User(
        id=10,
        display_name="Milan",
        email="milan@example.org",
        password_hash="existing-hash",
        is_active=True,
    )
    with pytest.raises(google.GoogleAccountConflict):
        google.resolve_google_user(
            AccountLookup([other]),
            {**claims, "sub": "other-subject", "email": "milan@example.org"},
        )  # type: ignore[arg-type]


def test_google_signin_endpoint_issues_trip_sathi_token(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    db = AccountLookup()
    monkeypatch.setattr(
        auth_api,
        "get_settings",
        lambda: SimpleNamespace(google_client_id=CLIENT_ID),
    )
    monkeypatch.setattr(
        auth_api,
        "verify_google_credential",
        lambda _credential, _client_id: {
            "sub": "google-subject-123",
            "email": "milan@gmail.com",
            "email_verified": True,
            "name": "Milan",
        },
    )

    response = Response()
    token = auth_api.google_login(
        GoogleCredentialRequest(credential="x" * 100),
        db,  # type: ignore[arg-type]
        response,
    )

    assert decode_access_token(token.access_token) == (41, 0)
    assert db.committed
    assert response.headers["cache-control"] == "no-store"


def test_google_signin_requires_a_configured_client_id(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        auth_api,
        "get_settings",
        lambda: SimpleNamespace(google_client_id=None),
    )

    with pytest.raises(HTTPException) as error:
        auth_api.google_login(
            GoogleCredentialRequest(credential="x" * 100),
            AccountLookup(),  # type: ignore[arg-type]
            Response(),
        )

    assert error.value.status_code == 503
