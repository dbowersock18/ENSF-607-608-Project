# Shared test setup
# Tests run against the database in TEST_DATABASE_URL, never the dev or prod database.
# Before the first database test, all tables in the test database are dropped and
# recreated from database/schema.sql, so the tests always match the current schema.
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import make_url, text

from app.core.config import settings

# Point the app at the test database. This must happen before app.core.db is imported,
# because that module creates the database engine from settings.database_url.
TEST_DATABASE_URL = settings.test_database_url
if TEST_DATABASE_URL:
    settings.database_url = TEST_DATABASE_URL
else:
    # No test database configured: use an address that cannot exist, so tests can never
    # reach the dev database by accident. Database tests are skipped (see below).
    settings.database_url = "mysql+pymysql://user:password@no-test-database.invalid/none"

from app.api.deps import get_bus  # noqa: E402
from app.core.db import engine  # noqa: E402
from app.events.bus import InMemoryEventBus  # noqa: E402
from app.events.subscriptions import SUBSCRIPTIONS  # noqa: E402
from app.main import app  # noqa: E402

SCHEMA_FILE = Path(__file__).resolve().parents[2] / "database" / "schema.sql"


def schema_statements():
    # Split schema.sql into single statements: remove comments, then split on ";".
    sql = SCHEMA_FILE.read_text()
    sql = re.sub(r"/\*.*?\*/", "", sql, flags=re.DOTALL)
    sql = re.sub(r"--[^\n]*", "", sql)
    return [statement.strip() for statement in sql.split(";") if statement.strip()]


@pytest.fixture(scope="session")
def test_schema():
    # Runs once per test session, the first time a database test needs it.
    if not TEST_DATABASE_URL:
        pytest.skip("TEST_DATABASE_URL is not set in backend/.env")

    # Safety check: this fixture drops every table, so only run it on a test database.
    database_name = make_url(TEST_DATABASE_URL).database or ""
    if "test" not in database_name:
        pytest.exit(f"Refusing to drop tables in '{database_name}': the test database name must contain 'test'.")

    with engine.begin() as connection:
        connection.execute(text("SET FOREIGN_KEY_CHECKS = 0"))
        tables = connection.execute(text("SHOW TABLES")).scalars().all()
        for table in tables:
            connection.execute(text(f"DROP TABLE `{table}`"))
        connection.execute(text("SET FOREIGN_KEY_CHECKS = 1"))

        for statement in schema_statements():
            connection.execute(text(statement))


@pytest.fixture
def db(test_schema):
    # Empty every table before each test, so tests do not affect each other.
    with engine.begin() as connection:
        connection.execute(text("SET FOREIGN_KEY_CHECKS = 0"))
        for table in connection.execute(text("SHOW TABLES")).scalars().all():
            connection.execute(text(f"TRUNCATE TABLE `{table}`"))
        connection.execute(text("SET FOREIGN_KEY_CHECKS = 1"))
    return engine


@pytest.fixture
def bus():
    # In-memory bus with the real subscriptions: publishing an event runs its
    # consumers immediately, so a test can check the result straight away.
    return InMemoryEventBus(SUBSCRIPTIONS)


@pytest.fixture
def client(db, bus):
    # API client that uses the in-memory bus instead of RabbitMQ.
    # Startup (lifespan) does not run, because the client is not used in a "with" block.
    app.dependency_overrides[get_bus] = lambda: bus
    yield TestClient(app)
    app.dependency_overrides.clear()
