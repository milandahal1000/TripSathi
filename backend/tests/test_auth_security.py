"""Tests for account input, password, token and authorization controls."""

from datetime import UTC, datetime
from types import SimpleNamespace

import pytest
from fastapi import HTTPException, Response
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import SecretStr, ValidationError

from app.api.dependencies import get_current_admin, get_current_user
from app.api.v1.auth import login, logout, register
from app.core import rate_limit
from app.core.config import Settings, get_settings
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.main import app
from app.models import User
from app.schemas.auth import LoginRequest, RegisterRequest
from app.schemas.destinations import DestinationCreate, DestinationUpdate


def test_register_input_normalizes_email_and_rejects_public_role() -> None:
    payload = RegisterRequest(
        display_name="  Milan Dahal  ",
        email=" MILAN@Example.com ",
        phone_number=" +9779800000000 ",
        password="Trail#42",
    )

    assert payload.display_name == "Milan Dahal"
    assert payload.email == "milan@example.com"
    assert payload.phone_number == "+9779800000000"
    phone_only = RegisterRequest(
        display_name="Milan",
        phone_number="+9779800000000",
        password="Trail#42",
    )
    assert phone_only.email is None
    with pytest.raises(ValidationError, match="email address or phone number"):
        RegisterRequest(
            display_name="Milan",
            password="Trail#42",
        )
    with pytest.raises(ValidationError, match="E.164"):
        RegisterRequest(
            display_name="Milan",
            phone_number="9800000000",
            password="Trail#42",
        )
    with pytest.raises(ValidationError, match="role"):
        RegisterRequest.model_validate(
            {
                "display_name": "Milan",
                "email": "milan@example.com",
                "password": "Trail#42",
                "role": "admin",
            }
        )


@pytest.mark.parametrize(
    "password",
    ["Trai#42", "trail#42", "Trail#xx", "Trails42", "Trail 42", "A1!" + "x" * 126],
)
def test_registration_rejects_invalid_passwords(password: str) -> None:
    with pytest.raises(ValidationError):
        RegisterRequest(
            display_name="Milan", email="milan@example.com", password=password
        )


@pytest.mark.parametrize("password", ["TRAIL#42", "Éverest१_", "A1!" + "x" * 125])
def test_registration_accepts_passwords_at_boundaries_and_unicode(
    password: str,
) -> None:
    payload = RegisterRequest(
        display_name="Milan", email="milan@example.com", password=password
    )
    assert payload.password.get_secret_value() == password


def test_argon2_password_hashing() -> None:
    hashed = hash_password("a-long-enough-password")

    assert hashed.startswith("$argon2id$")
    assert verify_password("a-long-enough-password", hashed)
    assert not verify_password("wrong-password", hashed)


def test_login_rejects_malformed_email_and_unknown_fields() -> None:
    with pytest.raises(ValidationError):
        LoginRequest(email="not-an-email", password="password")
    phone_login = LoginRequest(phone_number=" +9779800000000 ", password="password")
    assert phone_login.identifier == "+9779800000000"
    with pytest.raises(ValidationError, match="role"):
        LoginRequest.model_validate(
            {"email": "milan@example.com", "password": "password", "role": "admin"}
        )


def test_token_contains_configured_expiry_and_user_version() -> None:
    token, expires_in = create_access_token(7, 3)

    assert expires_in == 30 * 60
    assert decode_access_token(token) == (7, 3)
    assert decode_access_token("malformed-token") is None


def test_settings_reject_short_secrets_and_excessive_expiry() -> None:
    with pytest.raises(ValidationError, match="32 bytes"):
        Settings(
            database_url="postgresql+psycopg://test:test@localhost/test",
            jwt_secret=SecretStr("short"),
        )
    with pytest.raises(ValidationError, match="32 bytes"):
        Settings(
            database_url="postgresql+psycopg://test:test@localhost/test",
            jwt_secret=SecretStr(
                "replace-this-with-a-unique-32-byte-or-longer-random-secret"
            ),
        )
    with pytest.raises(ValidationError, match="between 1 and 1440"):
        Settings(
            database_url="postgresql+psycopg://test:test@localhost/test",
            jwt_secret=SecretStr("this-is-a-test-secret-longer-than-32-bytes"),
            access_token_expire_minutes=1441,
        )


class UserLookup:
    def __init__(self, user: User | None) -> None:
        self.user = user

    def get(self, _model: type[User], _user_id: int) -> User | None:
        return self.user


def test_current_user_rejects_revoked_token_version() -> None:
    token, _ = create_access_token(7, 1)
    user = User(
        id=7,
        display_name="Milan",
        email="milan@example.com",
        password_hash="unused",
        token_version=2,
        is_active=True,
    )
    credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)

    with pytest.raises(HTTPException) as error:
        get_current_user(UserLookup(user), credentials)  # type: ignore[arg-type]

    assert error.value.status_code == 401
    assert error.value.headers == {"WWW-Authenticate": "Bearer"}


def test_current_user_accepts_matching_active_token() -> None:
    token, _ = create_access_token(7, 2)
    user = User(
        id=7,
        display_name="Milan",
        email="milan@example.com",
        password_hash="unused",
        token_version=2,
        is_active=True,
    )
    credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)

    assert get_current_user(UserLookup(user), credentials) is user  # type: ignore[arg-type]


def test_admin_dependency_denies_traveler_role() -> None:
    user = User(
        id=7,
        display_name="Milan",
        email="milan@example.com",
        password_hash="unused",
        role="user",
        token_version=0,
        is_active=True,
    )

    with pytest.raises(HTTPException) as error:
        get_current_admin(user)

    assert error.value.status_code == 403


def test_auth_rate_limit_returns_retry_after(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(rate_limit, "monotonic", lambda: 100.0)
    request = SimpleNamespace(client=SimpleNamespace(host="198.51.100.42"))
    rate_limit._attempts.pop("198.51.100.42", None)

    for _ in range(rate_limit.ATTEMPT_LIMIT):
        rate_limit.enforce_auth_rate_limit(request)  # type: ignore[arg-type]
    with pytest.raises(HTTPException) as error:
        rate_limit.enforce_auth_rate_limit(request)  # type: ignore[arg-type]

    assert error.value.status_code == 429
    assert error.value.headers["Retry-After"] == "60"


def test_admin_destination_inputs_reject_unsafe_or_invalid_values() -> None:
    with pytest.raises(ValidationError):
        DestinationCreate(id="D900", name_en="Test", latitude=91)
    with pytest.raises(ValidationError):
        DestinationCreate(id="D900", name_en="Test", source_url="javascript:alert(1)")
    with pytest.raises(ValidationError):
        DestinationUpdate.model_validate({"tags": None})
    with pytest.raises(ValidationError):
        DestinationUpdate.model_validate({})


class RegisterRecorder:
    def __init__(self) -> None:
        self.user: User | None = None
        self.committed = False

    def add(self, user: User) -> None:
        self.user = user

    def commit(self) -> None:
        self.committed = True

    def refresh(self, user: User) -> None:
        user.id = 8
        user.created_at = datetime(2026, 12, 9, tzinfo=UTC)


def test_registration_hashes_password_and_assigns_user_role() -> None:
    db = RegisterRecorder()
    payload = RegisterRequest(
        display_name="Milan",
        email="milan@example.com",
        password="Trail#42",
    )

    result = register(payload, db)  # type: ignore[arg-type]

    assert db.committed
    assert result.role == "user"
    assert result.password_hash != "Trail#42"
    assert verify_password("Trail#42", result.password_hash)


def test_phone_only_registration_keeps_email_empty() -> None:
    db = RegisterRecorder()
    payload = RegisterRequest(
        display_name="Milan",
        phone_number="+9779800000000",
        password="Trail#42",
    )

    result = register(payload, db)  # type: ignore[arg-type]

    assert result.email is None
    assert result.phone_number == "+9779800000000"
    assert result.role == "user"


class LoginLookup:
    def __init__(self, user: User | None) -> None:
        self.user = user
        self.where_clause = ""

    def scalar(self, statement: object) -> User | None:
        self.where_clause = str(statement.whereclause)  # type: ignore[attr-defined]
        return self.user


def test_login_accepts_an_existing_pre_policy_password() -> None:
    user = User(
        id=11,
        display_name="Milan",
        email="milan@example.com",
        password_hash=hash_password("a-long-enough-password"),
        token_version=4,
        is_active=True,
    )
    payload = LoginRequest(email="milan@example.com", password="a-long-enough-password")

    response_headers = Response()
    response = login(payload, LoginLookup(user), response_headers)  # type: ignore[arg-type]

    assert response.expires_in == 1800
    assert decode_access_token(response.access_token) == (11, 4)
    assert response_headers.headers["cache-control"] == "no-store"


def test_login_uses_generic_error_for_unknown_email() -> None:
    payload = LoginRequest(email="missing@example.com", password="some-password")

    with pytest.raises(HTTPException) as error:
        login(payload, LoginLookup(None), Response())  # type: ignore[arg-type]

    assert error.value.status_code == 401
    assert error.value.detail == "Invalid login credentials."


def test_login_accepts_phone_number_as_identifier() -> None:
    user = User(
        id=12,
        display_name="Milan",
        email=None,
        phone_number="+9779800000000",
        password_hash=hash_password("a-long-enough-password"),
        token_version=2,
        is_active=True,
    )
    payload = LoginRequest(
        identifier="+9779800000000", password="a-long-enough-password"
    )

    db = LoginLookup(user)
    result = login(payload, db, Response())  # type: ignore[arg-type]

    assert decode_access_token(result.access_token) == (12, 2)
    assert "users.phone_number" in db.where_clause


def test_logout_increments_token_version() -> None:
    user = User(
        id=7,
        display_name="Milan",
        email="milan@example.com",
        password_hash="unused",
        token_version=0,
        is_active=True,
    )

    class CommitRecorder:
        committed = False

        def commit(self) -> None:
            self.committed = True

    db = CommitRecorder()
    response = logout(user=user, db=db)  # type: ignore[arg-type]

    assert user.token_version == 1
    assert db.committed
    assert response.status_code == 204


def test_auth_and_admin_routes_are_registered() -> None:
    paths = app.openapi()["paths"]

    assert "/api/v1/auth/register" in paths
    assert "/api/v1/auth/login" in paths
    assert "/api/v1/auth/google" in paths
    assert "/api/v1/auth/me" in paths
    assert "/api/v1/auth/logout" in paths
    assert "/api/v1/admin/destinations" in paths
    assert "/api/v1/admin/destinations/{destination_id}" in paths
    assert decode_access_token(create_access_token(7, 0)[0]) == (7, 0)
    assert get_settings().access_token_expire_minutes == 30
