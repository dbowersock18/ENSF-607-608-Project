# Application settings
from pathlib import Path

from pydantic import field_validator, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

# Path to backend/.env, so it is found no matter which folder the app is started from.
ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    # Read values from backend/.env. Real environment variables take priority.
    # extra="ignore" ignores any extra fields in the .env file that are not defined in this model.
    # hide_input_in_errors=True prevents sensitive values from being printed in error messages.
    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore", hide_input_in_errors=True)

    database_url: str
    test_database_url: str = ""
    rabbitmq_url: str = ""
    
    # JWT secret key for signing access tokens.
    jwt_secret_key: SecretStr = Field(min_length=32)
    access_token_expire_minutes: int = Field(default=30, ge=1, le=1440)# expire limit 1 day

    # Best-before dates are calendar dates where the market is, not in UTC.
    market_timezone: str = "America/Edmonton"
    # Warn sellers when a product is this many days or fewer from its best-before date.
    best_before_alert_days: int = Field(default=1, ge=0, le=14)

    # Browser origins allowed to call the API from another address, comma-separated.
    # The local Vite dev and preview servers by default. Not needed in production when the
    # frontend and API are served from the same address (see deploy/Caddyfile).
    cors_origins: str = "http://localhost:5173,http://localhost:4173"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @field_validator("database_url", "test_database_url")
    @classmethod
    def use_pymysql_driver(cls, url: str) -> str:
        # Hosting providers give "mysql://" URLs; SQLAlchemy needs to be told to use PyMySQL.
        if url.startswith("mysql://"):
            return "mysql+pymysql://" + url.removeprefix("mysql://")
        return url


settings = Settings()
