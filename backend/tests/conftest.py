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
from app.core.security import get_current_seller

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
    # Clear all tables before each test.
    with engine.begin() as connection:
        connection.execute(text("SET FOREIGN_KEY_CHECKS = 0"))

        for table in connection.execute(text("SHOW TABLES")).scalars().all():
            connection.execute(text(f"TRUNCATE TABLE `{table}`"))

        connection.execute(text("SET FOREIGN_KEY_CHECKS = 1"))

        # Create a seller user.
        connection.execute(
            text("""
                INSERT INTO users
                    (id, username, password_hash, email, role, is_active)
                VALUES
                    (1, 'test_seller', 'test_password_hash',
                     'seller@example.com', 'seller', TRUE)
            """)
        )

        # Create an address owned by the seller.
        connection.execute(
            text("""
                INSERT INTO addresses
                    (id, owner_user_id, street, city, province, postal_code, country)
                VALUES
                    (1, 1, '123 Test Street', 'Calgary', 'AB',
                     'T2P 1A1', 'Canada')
            """)
        )

        # Create the seller profile.
        connection.execute(
            text("""
                INSERT INTO sellers (user_id, display_name, address_id)
                VALUES (1, 'Test Seller', 1)
            """)
        )

        # Create a store using the existing address.
        # address_id is required and UNIQUE in the updated schema.
        connection.execute(
            text("""
                INSERT INTO stores
                    (id, seller_user_id, name, description, address_id, is_active)
                VALUES
                    (1, 1, 'Test Farm Store', 'Store for API tests', 1, TRUE)
            """)
        )

        # Create a product owned by the same seller.
        connection.execute(
            text("""
                INSERT INTO products
                    (id, seller_user_id, name, description, category, is_active)
                VALUES
                    (1, 1, 'Tomatoes', 'Test product for API tests',
                     'Vegetables', TRUE)
            """)
        )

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

        # Simulate an authenticated seller for listing API tests.
    app.dependency_overrides[get_current_seller] = lambda: {
        "id": 1,
        "username": "test_seller",
        "email": "seller@example.com",
        "role": "seller",
        "is_active": True,
    }

    yield TestClient(app)
    app.dependency_overrides.clear()
