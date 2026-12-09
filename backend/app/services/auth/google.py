"""Google ID-token verification and account resolution."""

import re
from typing import Any

import jwt
from jwt import PyJWKClient, PyJWKClientConnectionError, PyJWKClientError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import User

GOOGLE_JWKS_URL = "https://www.googleapis.com/oauth2/v3/certs"
_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", flags=re.ASCII)
_google_keys = PyJWKClient(GOOGLE_JWKS_URL, timeout=5, lifespan=300)


class InvalidGoogleCredential(Exception):
    """The supplied token is not a valid Google identity credential."""


class GoogleKeyServiceUnavailable(Exception):
    """Google's public signing keys could not be fetched."""


class GoogleAccountConflict(Exception):
    """A Google identity cannot safely be associated with the matching email."""


def verify_google_credential(credential: str, client_id: str) -> dict[str, Any]:
    """Verify signature and OIDC claims using Google's rotating public keys."""

    try:
        key = _google_keys.get_signing_key_from_jwt(credential).key
    except PyJWKClientConnectionError as error:
        raise GoogleKeyServiceUnavailable from error
    except PyJWKClientError as error:
        raise InvalidGoogleCredential from error

    try:
        claims = jwt.decode(
            credential,
            key,
            algorithms=["RS256"],
            audience=client_id,
            issuer=["accounts.google.com", "https://accounts.google.com"],
            options={"require": ["exp", "iat", "sub", "email", "email_verified"]},
        )
    except jwt.InvalidTokenError as error:
        raise InvalidGoogleCredential from error

    subject = claims.get("sub")
    email = claims.get("email")
    if (
        not isinstance(subject, str)
        or not subject
        or len(subject) > 255
        or not isinstance(email, str)
        or len(email) > 320
        or not _EMAIL_PATTERN.fullmatch(email.strip())
        or claims.get("email_verified") is not True
        or (claims.get("azp") is not None and claims["azp"] != client_id)
        or (
            isinstance(claims.get("aud"), list)
            and len(claims["aud"]) > 1
            and claims.get("azp") != client_id
        )
    ):
        raise InvalidGoogleCredential
    return claims


def resolve_google_user(db: Session, claims: dict[str, Any]) -> User:
    """Find or create a user by Google's stable subject, linking trusted email."""

    subject = claims["sub"]
    email = claims["email"].strip().lower()
    user = db.scalar(select(User).where(User.google_subject == subject))
    if user is not None:
        return user

    user = db.scalar(select(User).where(User.email == email))
    if user is not None:
        if not user.is_active:
            return user
        if user.google_subject is not None or not _google_is_authoritative_email(
            email, claims
        ):
            raise GoogleAccountConflict
        user.google_subject = subject
        return user

    display_name = claims.get("name")
    if not isinstance(display_name, str) or not display_name.strip():
        display_name = email.partition("@")[0]
    user = User(
        display_name=display_name.strip()[:120],
        email=email,
        password_hash=None,
        google_subject=subject,
        role="user",
        token_version=0,
        is_active=True,
    )
    db.add(user)
    return user


def _google_is_authoritative_email(email: str, claims: dict[str, Any]) -> bool:
    """Only link Google email to an existing account when Google vouches for it."""

    domain = email.rpartition("@")[2]
    return domain.casefold() == "gmail.com" or bool(claims.get("hd"))
