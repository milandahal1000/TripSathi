"""Environment-backed application configuration."""

from functools import lru_cache

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings needed by the API foundation."""

    database_url: str
    jwt_secret: SecretStr
    ors_local: bool = False
    ors_api_key: SecretStr | None = None
    google_client_id: str | None = None
    access_token_expire_minutes: int = 30
    environment: str = "development"
    cors_origins: str = "http://localhost:5173"

    model_config = SettingsConfigDict(extra="ignore")

    @field_validator("jwt_secret")
    @classmethod
    def require_strong_jwt_secret(cls, value: SecretStr) -> SecretStr:
        secret = value.get_secret_value()
        if len(secret.encode("utf-8")) < 32 or secret.startswith("replace-this-"):
            raise ValueError("JWT_SECRET must be at least 32 bytes")
        return value

    @field_validator("access_token_expire_minutes")
    @classmethod
    def require_valid_token_lifetime(cls, value: int) -> int:
        if not 1 <= value <= 1440:
            raise ValueError("ACCESS_TOKEN_EXPIRE_MINUTES must be between 1 and 1440")
        return value

    @property
    def allowed_origins(self) -> list[str]:
        """Parse the comma-separated CORS origin allowlist."""

        return [
            origin.strip() for origin in self.cors_origins.split(",") if origin.strip()
        ]


@lru_cache
def get_settings() -> Settings:
    """Return cached settings for this application process."""

    return Settings()
