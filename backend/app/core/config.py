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

    @field_validator("database_url", "test_database_url")
    @classmethod
    def use_pymysql_driver(cls, url: str) -> str:
        # Hosting providers give "mysql://" URLs; SQLAlchemy needs to be told to use PyMySQL.
        if url.startswith("mysql://"):
            return "mysql+pymysql://" + url.removeprefix("mysql://")
        return url


settings = Settings()
