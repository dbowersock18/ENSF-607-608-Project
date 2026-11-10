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

# Point the application to the dedicated test database.
# This must happen BEFORE app.core.db is imported.

TEST_DATABASE_URL = settings.test_database_url

if not TEST_DATABASE_URL:
    pytest.exit("TEST_DATABASE_URL is not configured.")

test_db_url = make_url(TEST_DATABASE_URL)
main_db_url = make_url(settings.database_url)

if test_db_url.database != "app_test":
    pytest.exit("Refusing to run tests: expected app_test database.")

if test_db_url.database == main_db_url.database:
    pytest.exit("Test database cannot be the main database.")

if test_db_url.drivername != "mysql+pymysql":
    pytest.exit("Expected mysql+pymysql driver.")

settings.database_url = TEST_DATABASE_URL

from app.api.deps import get_bus  # noqa: E402
from app.core.db import engine  # noqa: E402
from app.core.security import (
    get_current_seller,
    get_current_buyer,
    get_current_user,
)
from app.events.bus import InMemoryEventBus  # noqa: E402
from app.events.subscriptions import SUBSCRIPTIONS  # noqa: E402
from app.main import app  # noqa: E402


SCHEMA_FILE = (
    Path(__file__).resolve().parents[2] / "database" / "schema.sql"
)


def schema_statements():
    """Remove SQL comments and split schema.sql into individual statements."""
    sql = SCHEMA_FILE.read_text()

    # Remove block comments.
    sql = re.sub(r"/\*.*?\*/", "", sql, flags=re.DOTALL)

    # Remove single-line SQL comments.
    sql = re.sub(r"--.*?$", "", sql, flags=re.MULTILINE)

    return [
        statement.strip()
        for statement in sql.split(";")
        if statement.strip()
    ]


@pytest.fixture(scope="session")
def test_schema():
    """Recreate the dedicated test database schema once per test session."""

    if not TEST_DATABASE_URL:
        pytest.skip("TEST_DATABASE_URL is not set in backend/.env")

    # Safety check: this fixture drops every table in the selected database.
    database_name = make_url(TEST_DATABASE_URL).database or ""

    if database_name != "app_test":
        pytest.exit(
            f"Refusing to drop tables in '{database_name}': "
            "the expected test database is 'app_test'."
        )

    with engine.begin() as connection:
        connection.execute(text("SET FOREIGN_KEY_CHECKS = 0"))

        tables = connection.execute(
            text("SHOW TABLES")
        ).scalars().all()

        for table in tables:
            connection.execute(
                text(f"DROP TABLE `{table}`")
            )

        connection.execute(text("SET FOREIGN_KEY_CHECKS = 1"))

        # Recreate all tables using the current schema.sql.
        for statement in schema_statements():
            connection.execute(text(statement))


@pytest.fixture
def db(test_schema):
    """Clear the database and insert shared test data before each test."""

    with engine.begin() as connection:

        # Verify the actual database connected to by engine.
        actual_database = connection.execute(
            text("SELECT DATABASE()")
        ).scalar()

        if actual_database != "app_test":
            pytest.exit(
                f"Refusing to clear tables: engine is connected to "
                f"'{actual_database}', not 'app_test'."
            )

        # Continue with existing database cleanup.
        connection.execute(text("SET FOREIGN_KEY_CHECKS = 0"))

        tables = connection.execute(
            text("SHOW TABLES")
        ).scalars().all()

        for table in tables:
            connection.execute(
                text(f"TRUNCATE TABLE `{table}`")
            )

        connection.execute(text("SET FOREIGN_KEY_CHECKS = 1"))

        # 1. Create a seller user.
        connection.execute(
            text("""
                INSERT INTO users
                    (id, username, password_hash, email, role, is_active)
                VALUES
                    (1, 'test_seller', 'test_password_hash',
                     'seller@example.com', 'seller', TRUE)
            """)
        )

        # 2. Create an address owned by the seller.
        connection.execute(
            text("""
                INSERT INTO addresses
                    (id, owner_user_id, street, city, province,
                     postal_code, country)
                VALUES
                    (1, 1, '123 Test Street', 'Calgary', 'AB',
                     'T2P 1A1', 'Canada')
            """)
        )

        # 3. Create the seller profile.
        connection.execute(
            text("""
                INSERT INTO sellers
                    (user_id, display_name, address_id)
                VALUES
                    (1, 'Test Seller', 1)
            """)
        )

        # 4. Create a store belonging to the seller.
        # address_id is required and UNIQUE in the updated schema.
        connection.execute(
            text("""
                INSERT INTO stores
                    (id, seller_user_id, name, description,
                     address_id, is_active)
                VALUES
                    (1, 1, 'Test Farm Store', 'Store for API tests',
                     1, TRUE)
            """)
        )

        # 5. Create a listing belonging to the store.
        connection.execute(
            text("""
                INSERT INTO listings
                    (id, store_id, title, description, is_active)
                VALUES
                    (1, 1, 'Test Vegetable Listing',
                     'Listing for API tests', TRUE)
            """)
        )

        # 6. Create a product belonging to the listing.
        connection.execute(
            text("""
                INSERT INTO products
                    (id, listing_id, name, description,
                     category, price, unit, is_active)
                VALUES
                    (1, 1, 'Tomatoes', 'Test product for API tests',
                     'Vegetables', 6.50, 'kg', TRUE)
            """)
        )

    return engine


@pytest.fixture
def bus():
    """
    Use the in-memory event bus with the real subscriptions.

    Publishing an event runs its subscribed consumers immediately,
    allowing tests to check the result without RabbitMQ.
    """
    return InMemoryEventBus(SUBSCRIPTIONS)


@pytest.fixture
def client(db, bus):
    """Create an API test client using the test database and in-memory bus."""

    # Replace the real event bus with the in-memory bus.
    app.dependency_overrides[get_bus] = lambda: bus

    # Simulate an authenticated seller for seller-protected API endpoints.
    app.dependency_overrides[get_current_seller] = lambda: {
        "id": 1,
        "username": "test_seller",
        "email": "seller@example.com",
        "role": "seller",
        "is_active": True,
    }

    try:
        # Lifespan startup does not run because TestClient is not used as a context manager.
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()

@pytest.fixture
def buyer_client(db, bus):
    """Create an API test client authenticated as a buyer."""

    # Create a buyer user and buyer profile for API order tests.
    with db.begin() as connection:
        connection.execute(
            text("""
                INSERT INTO users
                    (id, username, password_hash, email, role, is_active)
                VALUES
                    (2, 'test_buyer', 'test_password_hash',
                     'buyer@example.com', 'buyer', TRUE)
            """)
        )

        connection.execute(
            text("""
                INSERT INTO buyers (user_id)
                VALUES (2)
            """)
        )

    app.dependency_overrides[get_bus] = lambda: bus

    buyer_user = {
        "id": 2,
        "username": "test_buyer",
        "email": "buyer@example.com",
        "role": "buyer",
        "is_active": True,
    }

    # Simulate buyer authentication for protected order endpoints.
    app.dependency_overrides[get_current_buyer] = lambda: buyer_user
    app.dependency_overrides[get_current_user] = lambda: buyer_user

    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()
