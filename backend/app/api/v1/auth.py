"""Registration, login, current-user and logout endpoints."""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.core.config import get_settings
from app.core.rate_limit import enforce_auth_rate_limit
from app.core.security import (
    create_access_token,
    hash_password,
    verify_password,
    verify_unknown_account_password,
)
from app.db.session import get_db
from app.models import User
from app.schemas.auth import (
    GoogleCredentialRequest,
    LoginRequest,
    PasswordChange,
    PreferenceUpdate,
    ProfileUpdate,
    RegisterRequest,
    TokenResponse,
    UserRead,
)
from app.services.auth.google import (
    GoogleAccountConflict,
    GoogleKeyServiceUnavailable,
    InvalidGoogleCredential,
    resolve_google_user,
    verify_google_credential,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/auth", tags=["auth"])
DbSession = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]


def _invalid_credentials() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid login credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )


@router.post(
    "/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(enforce_auth_rate_limit)],
)
def register(payload: RegisterRequest, db: DbSession) -> User:
    """Create a traveler account; public registration always assigns user role."""

    user = User(
        display_name=payload.display_name,
        email=payload.email,
        phone_number=payload.phone_number,
        password_hash=hash_password(payload.password.get_secret_value()),
        role="user",
        token_version=0,
    )
    db.add(user)
    return _save_account(user, db)


def _save_account(user: User, db: Session) -> User:
    try:
        db.commit()
        db.refresh(user)
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with that email or phone number already exists.",
        ) from error
    return user


@router.post(
    "/login",
    response_model=TokenResponse,
    dependencies=[Depends(enforce_auth_rate_limit)],
)
def login(payload: LoginRequest, db: DbSession, response: Response) -> TokenResponse:
    """Verify credentials and issue a short-lived bearer token."""

    if "@" in payload.identifier:
        statement = select(User).where(User.email == payload.identifier)
    else:
        statement = select(User).where(User.phone_number == payload.identifier)
    user = db.scalar(statement)
    password = payload.password.get_secret_value()
    if user is None or user.password_hash is None:
        verify_unknown_account_password(password)
        raise _invalid_credentials()
    if not verify_password(password, user.password_hash) or not user.is_active:
        raise _invalid_credentials()

    access_token, expires_in = create_access_token(user.id, user.token_version)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    return TokenResponse(access_token=access_token, expires_in=expires_in)


@router.post(
    "/google",
    response_model=TokenResponse,
    dependencies=[Depends(enforce_auth_rate_limit)],
)
def google_login(
    payload: GoogleCredentialRequest, db: DbSession, response: Response
) -> TokenResponse:
    """Verify a Google ID token, resolve its account and issue a TripSathi token."""

    client_id = get_settings().google_client_id
    if not client_id:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google sign-in is not configured.",
        )
    try:
        claims = verify_google_credential(
            payload.credential.get_secret_value(), client_id
        )
    except InvalidGoogleCredential as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Google credential.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from error
    except GoogleKeyServiceUnavailable as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google sign-in is temporarily unavailable.",
        ) from error

    try:
        user = resolve_google_user(db, claims)
        if not user.is_active:
            raise _invalid_credentials()
        db.commit()
    except GoogleAccountConflict as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Sign in with the account's existing login method.",
        ) from error
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This Google account conflicts with an existing account.",
        ) from error

    access_token, expires_in = create_access_token(user.id, user.token_version)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    return TokenResponse(access_token=access_token, expires_in=expires_in)


@router.get("/me", response_model=UserRead)
def current_user(user: CurrentUser, response: Response) -> User:
    """Return the profile belonging to the current valid access token."""

    response.headers["Cache-Control"] = "no-store"
    return user


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(user: CurrentUser, db: DbSession) -> Response:
    """Revoke all of this user's access tokens immediately."""

    user.token_version += 1
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


def _lock_account(user: User, db: Session) -> None:
    """Reject stale sessions even if a password change raced this request."""
    version = user.token_version
    db.refresh(user, with_for_update=True)
    if not user.is_active or user.token_version != version:
        raise _invalid_credentials()


def _check_password(user: User, password: str) -> None:
    if (
        not user.password_hash
        or not password
        or not verify_password(password, user.password_hash)
    ):
        raise HTTPException(403, "Check your current password and try again.")


@router.put(
    "/me", response_model=UserRead, dependencies=[Depends(enforce_auth_rate_limit)]
)
def update_profile(
    payload: ProfileUpdate, user: CurrentUser, db: DbSession, response: Response
) -> User:
    _lock_account(user, db)
    if user.google_linked and payload.email != user.email:
        raise HTTPException(403, "Your linked Google email cannot be changed here.")
    if payload.email != user.email or payload.phone_number != user.phone_number:
        _check_password(
            user,
            payload.current_password.get_secret_value()
            if payload.current_password
            else "",
        )
        user.email = payload.email
        user.phone_number = payload.phone_number
    user.display_name = payload.display_name
    response.headers["Cache-Control"] = "no-store"
    return _save_account(user, db)


@router.put("/me/preferences", response_model=UserRead)
def save_preferences(
    payload: PreferenceUpdate, user: CurrentUser, db: DbSession, response: Response
) -> User:
    preferences = payload.travel_preferences
    user.travel_preferences = (
        preferences.model_dump(mode="json") if preferences else None
    )
    response.headers["Cache-Control"] = "no-store"
    return _save_account(user, db)


@router.put(
    "/me/password", status_code=204, dependencies=[Depends(enforce_auth_rate_limit)]
)
def change_password(
    payload: PasswordChange, user: CurrentUser, db: DbSession
) -> Response:
    _lock_account(user, db)
    current = payload.current_password.get_secret_value()
    _check_password(user, current)
    password = payload.password.get_secret_value()
    if current == password:
        raise HTTPException(422, "Choose a different password.")
    user.password_hash = hash_password(password)
    user.token_version += 1
    db.commit()
    return Response(status_code=204)
