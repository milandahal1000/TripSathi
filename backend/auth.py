"""Same-origin traveler accounts and revocable browser sessions."""

import os
import secrets
from collections import deque
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from functools import lru_cache, partial
from hashlib import sha256
from threading import Lock
from time import monotonic, time
from typing import Annotated, Literal
from unicodedata import category
from uuid import uuid4

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from email_validator import validate_email
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from google.auth import exceptions
from google.auth.transport.requests import Request as GoogleRequest
from google.oauth2 import id_token
from pydantic import AfterValidator, BaseModel, ConfigDict, Field, SecretStr
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from accounts import accounts, administrators, sessions

PASSWORDS = PasswordHasher()
DUMMY_HASH = PASSWORDS.hash(secrets.token_urlsafe(32))
SESSION = "tripsathi_session"
CHALLENGE = "tripsathi_google"
LIFETIME = timedelta(days=7)
GOOGLE_ID = os.getenv("GOOGLE_CLIENT_ID", "").strip()
GOOGLE_ORIGIN = os.getenv("GOOGLE_ORIGIN", "").rstrip("/")
PUBLIC_ORIGIN = os.getenv("PUBLIC_ORIGIN", "").rstrip("/")
lock = Lock()


def normalize_email(email):
    return validate_email(email.strip(), check_deliverability=False).normalized.lower()


PASSWORD_HINT = (
    "Use 8–128 characters with an uppercase letter, a lowercase letter, "
    "a number and a special character."
)


def password_content(value):
    categories = {category(char) for char in value.get_secret_value()}
    if not {"Lu", "Ll", "Nd"} <= categories or not any(
        group.startswith(("P", "S")) for group in categories
    ):
        raise ValueError(PASSWORD_HINT)
    return value


Name = Annotated[str, Field(max_length=80, pattern=r"\S")]
Email = Annotated[str, Field(max_length=254), AfterValidator(normalize_email)]
Password = Annotated[SecretStr, Field(min_length=1, max_length=128)]
NewPassword = Annotated[
    SecretStr, Field(min_length=8, max_length=128), AfterValidator(password_content)
]
Credential = Annotated[SecretStr, Field(min_length=1, max_length=8192)]


class AccountRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Login(AccountRequest):
    email: Email
    password: Password


class Registration(AccountRequest):
    name: Name
    email: Email
    password: NewPassword


class GoogleCredential(AccountRequest):
    credential: Credential
    link: bool = Field(default=False, strict=True)


class Confirmation(AccountRequest):
    current_password: Password | None = None
    credential: Credential | None = None


class EditProfile(Confirmation):
    name: Name
    email: Email


class ChangePassword(Confirmation):
    new_password: NewPassword


class DeleteAccount(Confirmation):
    confirm: Literal["delete"]


@lru_cache(maxsize=4096)
def attempts(address):
    return deque()


def check_request(request: Request, response: Response):
    response.headers["Cache-Control"] = "no-store"
    if request.method == "GET":
        return
    # A cross-origin form cannot set this header. No CORS preflights are granted.
    origin = request.headers.get("origin")
    expected = PUBLIC_ORIGIN or str(request.base_url).rstrip("/")
    if request.headers.get("x-tripsathi") != "1" or (origin and origin != expected):
        raise HTTPException(403, "Open TripSathi in this tab and try again.")
    if request.url.path.endswith(
        ("/login", "/register", "/google", "/profile", "/password", "/delete")
    ):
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
        secure=request.url.scheme == "https" or PUBLIC_ORIGIN.startswith("https://"),
        path="/api/auth",
    )


def digest(value):
    return sha256(value.encode()).digest()


def current(connection, request, *, lock=False):
    token = request.cookies.get(SESSION)
    if not token:
        return None
    query = (
        select(accounts)
        .join(sessions)
        .where(sessions.c.digest == digest(token), sessions.c.expires_at > func.now())
    )
    if lock:
        query = query.with_for_update(of=accounts)
    return connection.execute(query).first()


def is_admin(connection, account_id):
    return (
        connection.scalar(
            select(administrators.c.account_id).where(
                administrators.c.account_id == account_id
            )
        )
        is not None
    )


def public(connection, account):
    admin = is_admin(connection, account.id)
    return {
        "name": account.name,
        "email": account.email,
        "google": bool(account.google_sub),
        "has_password": bool(account.password_hash),
        "role": "admin" if admin else "traveler",
        "is_admin": admin,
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
    return public(connection, account)


@router.get("/session")
def session(request: Request):
    with database(request) as connection:
        account = current(connection, request)
        user = public(connection, account) if account else None
    return {
        "user": user,
        # Private mobile downloads use this stable owner key across email changes.
        "account_id": str(account.id) if account else None,
        "role": user["role"] if user else "guest",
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
        # A password or email change might have completed during verification.
        account = connection.execute(
            select(accounts)
            .where(
                accounts.c.id == account.id,
                accounts.c.password_hash == encoded,
                accounts.c.email == data.email,
            )
            .with_for_update()
        ).first()
        if not account:
            raise HTTPException(401, "Please sign in again.")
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


def google_identity(request, credential, *, recent=False):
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
        if recent and time() - claims["iat"] > 300:
            raise HTTPException(403, "Please verify with Google again.")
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
            select(accounts).where(accounts.c.google_sub == sub).with_for_update()
        ).first()
        if data.link:
            owner = current(connection, request, lock=True)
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


def verify_owner(request, owner, proof):
    if owner.password_hash:
        if proof.current_password:
            try:
                PASSWORDS.verify(
                    owner.password_hash, proof.current_password.get_secret_value()
                )
                return
            except VerificationError:
                pass
        raise HTTPException(403, "Your current password is incorrect.")
    if proof.credential:
        sub, _, _ = google_identity(
            request, proof.credential.get_secret_value(), recent=True
        )
        if owner.google_sub == sub:
            return
    raise HTTPException(
        403, "Verify with the Google account connected to this profile."
    )


@contextmanager
def editing(request, proof):
    with database(request) as connection:
        owner = current(connection, request)
    if not owner:
        raise HTTPException(401, "Please sign in again.")
    sensitive = not isinstance(proof, EditProfile) or proof.email != owner.email
    if sensitive:
        verify_owner(request, owner, proof)
    # Keep slow password and Google checks outside the transaction. Lock and
    # recheck the authenticated account before writing or revoking sessions.
    with database(request) as connection:
        if current(connection, request, lock=True) != owner:
            raise HTTPException(409, "Your account changed. Refresh and try again.")
        yield connection, owner, sensitive


def renew_sessions(connection, request, response, account):
    connection.execute(sessions.delete().where(sessions.c.account_id == account.id))
    return sign_in(connection, request, response, account)


@router.post("/profile")
def edit_profile(data: EditProfile, request: Request, response: Response):
    with editing(request, data) as (connection, owner, email_changed):
        try:
            account = connection.execute(
                accounts.update()
                .where(accounts.c.id == owner.id)
                .values(name=data.name.strip(), email=data.email)
                .returning(accounts)
            ).one()
        except IntegrityError as exc:
            if getattr(exc.orig, "sqlstate", None) == "23505":
                raise HTTPException(409, "This email is already in use.") from None
            raise
        if email_changed:
            return renew_sessions(connection, request, response, account)
        return public(connection, account)


@router.post("/password")
def change_password(data: ChangePassword, request: Request, response: Response):
    with editing(request, data) as (connection, owner, _):
        if data.current_password and data.new_password == data.current_password:
            raise HTTPException(422, "Choose a different password.")
        account = connection.execute(
            accounts.update()
            .where(accounts.c.id == owner.id)
            .values(password_hash=PASSWORDS.hash(data.new_password.get_secret_value()))
            .returning(accounts)
        ).one()
        return renew_sessions(connection, request, response, account)


@router.post("/delete")
def delete_account(data: DeleteAccount, request: Request, response: Response):
    with editing(request, data) as (connection, owner, _):
        # The foreign key removes all sessions, including those on other devices.
        connection.execute(accounts.delete().where(accounts.c.id == owner.id))
    cookie(response, request, SESSION, "", 0)
    return {"deleted": True}
