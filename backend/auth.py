"""Same-origin traveler accounts and revocable browser sessions."""

import os
import secrets
from collections import deque
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from functools import lru_cache, partial
from hashlib import sha256
from threading import Lock
from time import monotonic
from uuid import uuid4

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from email_validator import validate_email
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from google.auth import exceptions
from google.auth.transport.requests import Request as GoogleRequest
from google.oauth2 import id_token
from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import SQLAlchemyError

from accounts import accounts, sessions

PASSWORDS = PasswordHasher()
DUMMY_HASH = PASSWORDS.hash(secrets.token_urlsafe(32))
SESSION = "tripsathi_session"
CHALLENGE = "tripsathi_google"
LIFETIME = timedelta(days=7)
GOOGLE_ID = os.getenv("GOOGLE_CLIENT_ID", "").strip()
GOOGLE_ORIGIN = os.getenv("GOOGLE_ORIGIN", "").rstrip("/")
lock = Lock()


def normalize_email(email):
    return validate_email(email.strip(), check_deliverability=False).normalized.lower()


class Login(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: str = Field(max_length=254)
    password: SecretStr = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def email_address(cls, value):
        return normalize_email(value)


class Registration(Login):
    name: str = Field(max_length=80, pattern=r"\S")

    @field_validator("password")
    @classmethod
    def password_content(cls, value):
        if len(value) < 12 or not value.get_secret_value().strip():
            raise ValueError("Enter a password.")
        return value


class GoogleCredential(BaseModel):
    model_config = ConfigDict(extra="forbid")
    credential: SecretStr = Field(min_length=1, max_length=8192)
    link: bool = Field(default=False, strict=True)


@lru_cache(maxsize=4096)
def attempts(address):
    return deque()


def check_request(request: Request, response: Response):
    response.headers["Cache-Control"] = "no-store"
    if request.method == "GET":
        return
    # A cross-origin form cannot set this header. No CORS preflights are granted.
    origin = request.headers.get("origin")
    if request.headers.get("x-tripsathi") != "1" or (
        origin and origin != str(request.base_url).rstrip("/")
    ):
        raise HTTPException(403, "Open TripSathi in this tab and try again.")
    if request.url.path.endswith(("/login", "/register", "/google")):
        with lock:
            recent = attempts(request.client.host if request.client else "local")
            now = monotonic()
            while recent and now - recent[0] >= 60:
                recent.popleft()
            if len(recent) >= 15:
                raise HTTPException(
                    429,
                    "Too many attempts. Try again in a minute.",
                    headers={"Retry-After": "60"},
                )
            recent.append(now)


router = APIRouter(prefix="/api/auth", dependencies=[Depends(check_request)])


@contextmanager
def database(request):
    try:
        with request.app.state.engine.begin() as connection:
            yield connection
    except SQLAlchemyError:
        raise HTTPException(
            503, "Accounts are temporarily unavailable. Please try again."
        ) from None


def cookie(response, request, key, value, seconds):
    response.set_cookie(
        key,
        value,
        max_age=seconds,
        httponly=True,
        samesite="lax",
        secure=request.url.scheme == "https",
        path="/api/auth",
    )


def digest(value):
    return sha256(value.encode()).digest()


def current(connection, request):
    token = request.cookies.get(SESSION)
    if not token:
        return None
    return connection.execute(
        select(accounts)
        .join(sessions)
        .where(sessions.c.digest == digest(token), sessions.c.expires_at > func.now())
    ).first()


def public(account):
    return {
        "name": account.name,
        "email": account.email,
        "google": bool(account.google_sub),
    }


def sign_in(connection, request, response, account):
    token = secrets.token_urlsafe(32)
    connection.execute(
        sessions.delete().where(
            (sessions.c.digest == digest(request.cookies.get(SESSION, "")))
            | (sessions.c.expires_at <= func.now())
        )
    )
    connection.execute(
        sessions.insert().values(
            digest=digest(token),
            account_id=account.id,
            expires_at=datetime.now(UTC) + LIFETIME,
        )
    )
    cookie(response, request, SESSION, token, int(LIFETIME.total_seconds()))
    return public(account)


@router.get("/session")
def session(request: Request):
    with database(request) as connection:
        account = current(connection, request)
    return {
        "user": public(account) if account else None,
        "google_enabled": bool(GOOGLE_ID),
        "google_origin": GOOGLE_ORIGIN,
    }


@router.post("/register", status_code=201)
def register(data: Registration, request: Request, response: Response):
    encoded = PASSWORDS.hash(data.password.get_secret_value())
    with database(request) as connection:
        account = connection.execute(
            insert(accounts)
            .values(
                id=uuid4(),
                name=data.name.strip(),
                email=data.email,
                password_hash=encoded,
            )
            .on_conflict_do_nothing()
            .returning(accounts)
        ).first()
        if not account:
            raise HTTPException(
                409, "This email is already registered. Sign in instead."
            )
        return sign_in(connection, request, response, account)


@router.post("/login")
def login(data: Login, request: Request, response: Response):
    with database(request) as connection:
        account = connection.execute(
            select(accounts).where(accounts.c.email == data.email)
        ).first()
    encoded = account.password_hash if account else None
    password = data.password.get_secret_value()
    try:
        PASSWORDS.verify(encoded or DUMMY_HASH, password)
    except VerificationError:
        raise HTTPException(
            401, "Incorrect email or password. If you joined with Google, use Google."
        ) from None
    if not encoded:
        raise HTTPException(401, "Incorrect email or password.")
    with database(request) as connection:
        if PASSWORDS.check_needs_rehash(encoded):
            connection.execute(
                accounts.update()
                .where(accounts.c.id == account.id)
                .values(password_hash=PASSWORDS.hash(password))
            )
        return sign_in(connection, request, response, account)


@router.post("/logout")
def logout(request: Request, response: Response):
    with database(request) as connection:
        connection.execute(
            sessions.delete().where(
                sessions.c.digest == digest(request.cookies.get(SESSION, ""))
            )
        )
    cookie(response, request, SESSION, "", 0)
    return {"signed_out": True}


@router.post("/google/start")
def google_start(request: Request, response: Response):
    if not GOOGLE_ID:
        raise HTTPException(503, "Google sign-in is unavailable.")
    # Bind the Google SDK to this browser independently of the revocable login.
    # The SDK initializes once per page, including across logout and re-login.
    challenge = request.cookies.get(CHALLENGE)
    if not challenge:
        challenge = secrets.token_urlsafe(32)
        cookie(response, request, CHALLENGE, challenge, None)
    return {"client_id": GOOGLE_ID, "nonce": digest(challenge).hex()}


def google_identity(request, credential):
    challenge = request.cookies.get(CHALLENGE)
    if not GOOGLE_ID or not challenge:
        raise HTTPException(401, "Google sign-in expired. Refresh the page and retry.")
    try:
        claims = id_token.verify_oauth2_token(
            credential, partial(GoogleRequest(), timeout=5), audience=GOOGLE_ID
        )
        if (
            claims.get("nonce") != digest(challenge).hex()
            or claims.get("email_verified") is not True
            or not isinstance(claims.get("email"), str)
            or not isinstance(claims.get("sub"), str)
            or not 1 <= len(claims["sub"]) <= 255
        ):
            raise ValueError
        email = normalize_email(claims["email"])
        name = str(claims.get("name") or "").strip() or email.split("@")[0]
        return claims["sub"], email, name[:80]
    except exceptions.TransportError:
        raise HTTPException(503, "Couldn’t reach Google. Please try again.") from None
    except (
        ValueError,
        KeyError,
        TypeError,
        exceptions.GoogleAuthError,
    ):
        raise HTTPException(
            401, "Couldn’t verify your Google account. Please try again."
        ) from None


@router.post("/google")
def google(data: GoogleCredential, request: Request, response: Response):
    sub, email, name = google_identity(request, data.credential.get_secret_value())
    with database(request) as connection:
        account = connection.execute(
            select(accounts).where(accounts.c.google_sub == sub)
        ).first()
        if data.link:
            owner = current(connection, request)
            if not owner or owner.email != email or owner.google_sub or account:
                raise HTTPException(
                    409, "Choose the Google account with your TripSathi email."
                )
            account = connection.execute(
                accounts.update()
                .where(accounts.c.id == owner.id, accounts.c.google_sub.is_(None))
                .values(google_sub=sub)
                .returning(accounts)
            ).first()
        elif not account:
            account = connection.execute(
                insert(accounts)
                .values(id=uuid4(), name=name, email=email, google_sub=sub)
                .on_conflict_do_nothing()
                .returning(accounts)
            ).first()
        if not account:
            raise HTTPException(
                409,
                "Sign in with your password first, then connect Google in your account.",
            )
        return sign_in(connection, request, response, account)
