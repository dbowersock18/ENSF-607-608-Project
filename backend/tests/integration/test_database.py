# Database tests (ENSF 608): run SQL directly against the test database, loaded with
# database/seed.sql, to check that
#   - the database itself rejects invalid or inconsistent data (keys and constraints),
#     independently of the application, and
#   - every operation and stored procedure in database/sql_operations_queries.sql runs.
import re
from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DataError, IntegrityError, OperationalError

from app.core.db import engine
from tests.integration.test_seed import seed_statements

OPERATIONS_FILE = Path(__file__).resolve().parents[3] / "database" / "sql_operations_queries.sql"
REJECTED = (IntegrityError, OperationalError, DataError)


@pytest.fixture(scope="module")
def seeded(test_schema):
    with engine.begin() as connection:
        if connection.execute(text("SELECT DATABASE()")).scalar() != "app_test":
            pytest.exit("Refusing to load the seed: not connected to app_test.")
        connection.execute(text("SET FOREIGN_KEY_CHECKS = 0"))
        for table in connection.execute(text("SHOW TABLES")).scalars().all():
            connection.execute(text(f"TRUNCATE TABLE `{table}`"))
        connection.execute(text("SET FOREIGN_KEY_CHECKS = 1"))
        for statement in seed_statements():
            connection.execute(text(statement))
    return engine


# MySQL error codes for each kind of rule the database enforces.
FOREIGN_KEY = 1452        # a row refers to a row that does not exist
STILL_REFERENCED = 1451   # a row cannot be deleted while other rows refer to it
DUPLICATE = 1062          # unique key or primary key
CHECK = 3819              # CHECK constraint
INVALID_ENUM = 1265       # value not in the ENUM (strict mode)
NOT_NULL = 1048


def rejected(db, sql, code):
    # Run a statement that the database must refuse with the given error; leave the data
    # unchanged either way.
    with db.connect() as connection:
        transaction = connection.begin()
        try:
            with pytest.raises(REJECTED) as error:
                connection.exec_driver_sql(sql)
            assert error.value.orig.args[0] == code, error.value.orig.args
        finally:
            transaction.rollback()


def accepted(db, sql):
    with db.connect() as connection:
        transaction = connection.begin()
        try:
            connection.exec_driver_sql(sql)
        finally:
            transaction.rollback()


# --- Valid data is accepted ------------------------------------------------------------

def test_valid_rows_are_accepted(seeded):
    accepted(seeded, "INSERT INTO products (listing_id, name, category, price, unit) VALUES (1, 'Leeks', 'Vegetables', 3.25, 'kg')")
    accepted(seeded, "INSERT INTO reviews (order_id, rating) VALUES (21, 4)")  # completed, not reviewed yet


# --- Foreign keys -----------------------------------------------------------------------

@pytest.mark.parametrize("sql", [
    "INSERT INTO products (listing_id, name, category, price, unit) VALUES (9999, 'Ghost', 'Fruit', 1, 'kg')",
    "INSERT INTO order_items (order_id, product_id, product_name, quantity, unit_price, unit) VALUES (9999, 1, 'Carrots', 1, 2.50, 'kg')",
    "INSERT INTO reviews (order_id, rating) VALUES (9999, 5)",
    "INSERT INTO stores (seller_user_id, name, address_id) VALUES (1, 'Not a seller', 1)",  # user 1 is a buyer
], ids=["product-without-listing", "item-without-order", "review-without-order", "store-for-a-non-seller"])
def test_rows_must_reference_existing_rows(seeded, sql):
    rejected(seeded, sql, FOREIGN_KEY)


@pytest.mark.parametrize("sql", [
    "DELETE FROM stores WHERE id = 1",    # has listings and orders
    "DELETE FROM products WHERE id = 1",  # appears in orders
    "DELETE FROM orders WHERE id = 1",    # has items, a receipt, a payment and a review
], ids=["store-with-listings", "product-in-orders", "order-with-items"])
def test_rows_still_referenced_cannot_be_deleted(seeded, sql):
    rejected(seeded, sql, STILL_REFERENCED)


# --- Unique keys and primary keys -------------------------------------------------------

@pytest.mark.parametrize("sql", [
    "INSERT INTO users (username, password_hash, role) VALUES ('demo_alex', 'x', 'buyer')",
    "INSERT INTO reviews (order_id, rating) VALUES (1, 3)",                 # order 1 already reviewed
    "INSERT INTO promotions (product_id, discount_percent) VALUES (7, 10)",  # product 7 has one
    "INSERT INTO inventory (product_id, quantity_available) VALUES (1, 5)",  # one inventory row per product
    "INSERT INTO deliveries (order_id, pickup_store_name, pickup_address) VALUES (1, 'x', 'y')",
    "INSERT INTO order_items (order_id, product_id, product_name, quantity, unit_price, unit) VALUES (1, 1, 'Carrots', 1, 2.50, 'kg')",
    "INSERT INTO shopping_carts (buyer_user_id) VALUES (1), (1)",
], ids=["username", "one-review-per-order", "one-promotion-per-product", "one-inventory-per-product",
        "one-pickup-per-order", "product-twice-in-an-order", "one-cart-per-buyer"])
def test_duplicates_are_rejected(seeded, sql):
    rejected(seeded, sql, DUPLICATE)


# --- CHECK constraints, ENUMs and NOT NULL ------------------------------------------------

@pytest.mark.parametrize("sql", [
    "INSERT INTO products (listing_id, name, category, price, unit) VALUES (1, 'Leeks', 'Vegetables', -1, 'kg')",
    "INSERT INTO products (listing_id, name, category, price, unit) VALUES (1, 'Soap', 'Household', 1, 'bar')",
    "UPDATE inventory SET quantity_available = -1 WHERE product_id = 1",
    "INSERT INTO reviews (order_id, rating) VALUES (21, 6)",
    "UPDATE promotions SET discount_percent = 100 WHERE id = 1",
    "INSERT INTO order_items (order_id, product_id, product_name, quantity, unit_price, unit) VALUES (1, 3, 'Beans', 0, 4.50, 'kg')",
    "INSERT INTO users (username, password_hash, role) VALUES ('mallory', 'x', 'superuser')",
    "UPDATE item_requests SET status = 'lost' WHERE id = 1",
    "UPDATE payments SET card_last4 = NULL WHERE order_id = 2",  # a card payment needs its last 4 digits
], ids=["negative-price", "unknown-category", "negative-stock", "rating-above-5", "discount-of-100",
        "zero-quantity", "unknown-role", "unknown-request-status", "card-without-details"])
def test_invalid_values_are_rejected(seeded, sql):
    rejected(seeded, sql, CHECK)


def test_order_status_must_be_one_of_the_declared_values(seeded):
    rejected(seeded, "UPDATE orders SET status = 'shipped' WHERE id = 1", INVALID_ENUM)


def test_required_columns_cannot_be_null(seeded):
    rejected(seeded, "INSERT INTO orders (buyer_user_id, store_id, total_amount, buyer_name) VALUES (1, 1, 5.00, NULL)", NOT_NULL)


# --- SQL operations file ------------------------------------------------------------------

def operation_statements():
    # Split the file into statements, honouring DELIMITER (used around stored procedures)
    # and keeping each statement's operation number.
    statements, current, number, delimiter = [], [], None, ";"
    for line in OPERATIONS_FILE.read_text().splitlines():
        heading = re.match(r"^(\d{2}): ", line)
        if heading:
            number = heading.group(1)
        if line.strip().upper().startswith("DELIMITER"):
            delimiter = line.split()[1]
            continue
        if line.strip().startswith("--"):
            continue
        current.append(line)
        joined = "\n".join(current)
        stripped = re.sub(r"/\*.*?\*/", "", joined, flags=re.S).strip()
        if stripped.endswith(delimiter):
            statements.append((number, stripped[: -len(delimiter)].strip()))
            current = []
    return [(n, s) for n, s in statements if s]


def test_every_operation_and_stored_procedure_runs(seeded):
    counts = "SELECT (SELECT COUNT(*) FROM reviews), (SELECT COUNT(*) FROM item_requests), (SELECT discount_percent FROM promotions WHERE id = 2)"
    with seeded.connect() as connection:
        before = connection.execute(text(counts)).one()
        results = {}
        for number, sql in operation_statements():
            # No parameters are passed, so a literal % (as in DATE_FORMAT) is escaped for the driver.
            result = connection.exec_driver_sql(sql.replace("%", "%%"))
            if result.returns_rows:
                results.setdefault(number, []).append(result.fetchall())
        after = connection.execute(text(counts)).one()
        connection.commit()

    assert len({n for n, _ in operation_statements() if n}) == 27
    # The data changes ran inside a transaction that was rolled back.
    assert before == after
    # The stored procedures return results from the seed data.
    assert results["26"][-1], "products_near_best_before returned no rows"
    assert {row[0] for row in results["27"][-1]} == {"Vegetables", "Fruit", "Bakery", "Preserves"}
    # The review created in 21 was visible before being deleted in 24.
    assert results["21"][-1][0][1] is not None
