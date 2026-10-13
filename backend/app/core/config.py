# Application settings
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Path to backend/.env, so it is found no matter which folder the app is started from.
ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    # Read values from backend/.env. Real environment variables take priority.
    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    database_url: str
    test_database_url: str = ""
    rabbitmq_url: str = ""

    @field_validator("database_url", "test_database_url")
    @classmethod
    def use_pymysql_driver(cls, url: str) -> str:
        # Hosting providers give "mysql://" URLs; SQLAlchemy needs to be told to use PyMySQL.
        if url.startswith("mysql://"):
            return "mysql+pymysql://" + url.removeprefix("mysql://")
        return url


settings = Settings()
