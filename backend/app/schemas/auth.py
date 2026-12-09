"""Validated request and response models for account endpoints."""

import re
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator

_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", flags=re.ASCII)


def _normalized_email(value: str) -> str:
    email = value.strip().lower()
    if len(email) > 320 or not _EMAIL_PATTERN.fullmatch(email):
        raise ValueError("Enter a valid email address")
    return email


class RegisterRequest(BaseModel):
    """Public account registration; role assignment is never accepted."""

    model_config = ConfigDict(extra="forbid")

    display_name: str = Field(min_length=1, max_length=120)
    email: str
    password: SecretStr

    @field_validator("display_name")
    @classmethod
    def clean_display_name(cls, value: str) -> str:
        name = value.strip()
        if not name:
            raise ValueError("Name cannot be blank")
        return name

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return _normalized_email(value)

    @field_validator("password")
    @classmethod
    def validate_new_password(cls, value: SecretStr) -> SecretStr:
        password = value.get_secret_value()
        if not 12 <= len(password) <= 128:
            raise ValueError("Password must be between 12 and 128 characters")
        return value


class LoginRequest(BaseModel):
    """Account credentials for creating an access token."""

    model_config = ConfigDict(extra="forbid")

    email: str
    password: SecretStr

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return _normalized_email(value)

    @field_validator("password")
    @classmethod
    def validate_password_size(cls, value: SecretStr) -> SecretStr:
        if not 1 <= len(value.get_secret_value()) <= 128:
            raise ValueError("Password is required")
        return value


class UserRead(BaseModel):
    """Safe public profile fields; never returns password hashes."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    display_name: str
    email: str
    role: Literal["user", "admin"]
    created_at: datetime


class TokenResponse(BaseModel):
    """A short-lived bearer access token."""

    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int
