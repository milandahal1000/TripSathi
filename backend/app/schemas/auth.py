"""Validated request and response models for account endpoints."""

import re
from datetime import datetime
from typing import Literal
from unicodedata import category

from pydantic import (
    AliasChoices,
    BaseModel,
    ConfigDict,
    Field,
    SecretStr,
    field_validator,
    model_validator,
)

from app.schemas.recommendations import TravelerProfile

_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", flags=re.ASCII)
_E164_PATTERN = re.compile(r"^\+[1-9][0-9]{7,14}$", flags=re.ASCII)


def _normalized_email(value: str) -> str:
    email = value.strip().lower()
    if len(email) > 320 or not _EMAIL_PATTERN.fullmatch(email):
        raise ValueError("Enter a valid email address")
    return email


def _normalized_phone_number(value: str) -> str:
    phone_number = value.strip()
    if not _E164_PATTERN.fullmatch(phone_number):
        raise ValueError("Enter a phone number in international E.164 format")
    return phone_number


class PersonalDetails(BaseModel):
    model_config = ConfigDict(extra="forbid")

    display_name: str = Field(min_length=1, max_length=120)
    email: str | None = None
    phone_number: str | None = None

    @field_validator("display_name")
    @classmethod
    def clean_display_name(cls, value: str) -> str:
        name = value.strip()
        if not name:
            raise ValueError("Name cannot be blank")
        return name

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str | None) -> str | None:
        return _normalized_email(value) if value is not None else None

    @field_validator("phone_number")
    @classmethod
    def normalize_phone_number(cls, value: str | None) -> str | None:
        return _normalized_phone_number(value) if value is not None else None

    @model_validator(mode="after")
    def require_login_identifier(self) -> "PersonalDetails":
        if self.email is None and self.phone_number is None:
            raise ValueError("Provide an email address or phone number")
        return self


class ProfileUpdate(PersonalDetails):
    email: str | None
    phone_number: str | None
    current_password: SecretStr | None = Field(default=None, max_length=128)


class PreferenceUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    travel_preferences: TravelerProfile | None


class NewPassword(BaseModel):
    model_config = ConfigDict(extra="forbid")
    password: SecretStr

    @field_validator("password")
    @classmethod
    def validate_new_password(cls, value: SecretStr) -> SecretStr:
        password = value.get_secret_value()
        if not 8 <= len(password) <= 128:
            raise ValueError("Use between 8 and 128 characters for your password.")
        categories = {category(char) for char in password}
        if (
            "Lu" not in categories
            or "Nd" not in categories
            or not any(group.startswith(("P", "S")) for group in categories)
        ):
            raise ValueError(
                "Include at least one uppercase letter, one number, "
                "and one special character (such as ! or #)."
            )
        return value


class RegisterRequest(PersonalDetails, NewPassword):
    """Public registration accepts no role or account ID."""


class PasswordChange(NewPassword):
    current_password: SecretStr = Field(min_length=1, max_length=128)


class LoginRequest(BaseModel):
    """Account credentials for creating an access token."""

    model_config = ConfigDict(extra="forbid")

    identifier: str = Field(
        validation_alias=AliasChoices("identifier", "email", "phone_number")
    )
    password: SecretStr

    @field_validator("identifier")
    @classmethod
    def normalize_identifier(cls, value: str) -> str:
        if "@" in value:
            return _normalized_email(value)
        return _normalized_phone_number(value)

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
    email: str | None
    phone_number: str | None
    role: Literal["user", "admin"]
    created_at: datetime
    has_password: bool
    google_linked: bool
    travel_preferences: TravelerProfile | None


class TokenResponse(BaseModel):
    """A short-lived bearer access token."""

    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int


class GoogleCredentialRequest(BaseModel):
    """Google Identity Services credential sent by the web client."""

    model_config = ConfigDict(extra="forbid")

    credential: SecretStr = Field(min_length=50, max_length=8192)
