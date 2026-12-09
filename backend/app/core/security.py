"""Password hashing and signed access-token helpers."""

from datetime import UTC, datetime, timedelta

import jwt
from jwt import InvalidTokenError
from pwdlib import PasswordHash

from app.core.config import Settings, get_settings

password_hasher = PasswordHash.recommended()
_DUMMY_PASSWORD_HASH = password_hasher.hash("not-a-real-trip-sathi-password")


def hash_password(password: str) -> str:
    """Hash a password using the recommended Argon2id configuration."""

    return password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Compare a plaintext password against its Argon2id hash."""

    return password_hasher.verify(password, password_hash)


def verify_unknown_account_password(password: str) -> None:
    """Spend the same Argon2 work when a login email has no matching account."""

    password_hasher.verify(password, _DUMMY_PASSWORD_HASH)


def create_access_token(
    user_id: int,
    token_version: int,
    settings: Settings | None = None,
) -> tuple[str, int]:
    """Create a short-lived signed token and return it with its lifetime in seconds."""

    configuration = settings or get_settings()
    lifetime = configuration.access_token_expire_minutes * 60
    now = datetime.now(UTC)
    claims = {
        "sub": str(user_id),
        "ver": token_version,
        "type": "access",
        "iat": now,
        "exp": now + timedelta(seconds=lifetime),
    }
    token = jwt.encode(
        claims,
        configuration.jwt_secret.get_secret_value(),
        algorithm="HS256",
    )
    return token, lifetime


def decode_access_token(
    token: str, settings: Settings | None = None
) -> tuple[int, int] | None:
    """Return the user ID and token version for a valid access token."""

    configuration = settings or get_settings()
    try:
        claims = jwt.decode(
            token,
            configuration.jwt_secret.get_secret_value(),
            algorithms=["HS256"],
            options={"require": ["sub", "ver", "type", "iat", "exp"]},
        )
        user_id = int(claims["sub"])
        token_version = claims["ver"]
    except (InvalidTokenError, KeyError, TypeError, ValueError):
        return None

    if (
        user_id <= 0
        or not isinstance(token_version, int)
        or isinstance(token_version, bool)
        or token_version < 0
        or claims["type"] != "access"
    ):
        return None
    return user_id, token_version
