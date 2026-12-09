"""Registration, login, current-user and logout endpoints."""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.core.rate_limit import enforce_auth_rate_limit
from app.core.security import (
    create_access_token,
    hash_password,
    verify_password,
    verify_unknown_account_password,
)
from app.db.session import get_db
from app.models import User
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserRead

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/auth", tags=["auth"])
DbSession = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]


def _invalid_credentials() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid email or password.",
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
        password_hash=hash_password(payload.password.get_secret_value()),
        role="user",
        token_version=0,
    )
    db.add(user)
    try:
        db.commit()
        db.refresh(user)
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with that email already exists.",
        ) from error
    return user


@router.post(
    "/login",
    response_model=TokenResponse,
    dependencies=[Depends(enforce_auth_rate_limit)],
)
def login(payload: LoginRequest, db: DbSession, response: Response) -> TokenResponse:
    """Verify credentials and issue a short-lived bearer token."""

    user = db.scalar(select(User).where(User.email == payload.email))
    password = payload.password.get_secret_value()
    if user is None:
        verify_unknown_account_password(password)
        raise _invalid_credentials()
    if not verify_password(password, user.password_hash) or not user.is_active:
        raise _invalid_credentials()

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
