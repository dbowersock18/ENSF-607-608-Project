# Seed data tests: load database/seed.sql into the test database, then check that the demo
# data is consistent (as if it had been created through the app) and big enough to demo
# every feature.
from datetime import datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.db import engine
from app.core.dates import market_today
from app.core.security import verify_password
from app.main import app

SEED_FILE = Path(__file__).resolve().parents[3] / "database" / "seed.sql"
DEMO_PASSWORD = "MarketDemo2026!"


def seed_statements():
    # Split seed.sql into statements: drop comment lines, then split on semicolons that
    # are outside quoted strings (descriptions contain semicolons).
    sql = "\n".join(line for line in SEED_FILE.read_text().splitlines()
                    if not line.lstrip().startswith("--"))
    statements, current, quote = [], [], None
    for char in sql:
        if quote:
            current.append(char)
            if char == quote:
                quote = None
        elif char in ("'", '"'):
            quote = char
            current.append(char)
        elif char == ";":
            statements.append("".join(current).strip())
            current = []
        else:
            current.append(char)
    statements.append("".join(current).strip())
    # The test runs everything in one transaction of its own.
    return [s for s in statements if s and s.upper() not in ("START TRANSACTION", "COMMIT")]


@pytest.fixture(scope="module")
def seeded(test_schema):
    with engine.begin() as connection:
        if connection.execute(text("SELECT DATABASE()")).scalar() != "app_test":
            pytest.exit("Refusing to load the seed: not connected to app_test.")
        connection.execute(text("SET FOREIGN_KEY_CHECKS = 0"))
        for table in connection.execute(text("SHOW TABLES")).scalars().all():
            connection.execute(text(f"TRUNCATE TABLE `{table}`"))
        connection.execute(text("SET FOREIGN_KEY_CHECKS = 1"))
        # One connection, so the @password_hash variable is visible to every statement.
        for statement in seed_statements():
            connection.execute(text(statement))
    return engine


def rows(db, sql, **params):
    with db.connect() as connection:
        return connection.execute(text(sql), params).mappings().all()


def scalar(db, sql, **params):
    with db.connect() as connection:
        return connection.execute(text(sql), params).scalar()


# --- Size and variety -------------------------------------------------------------------

def test_seed_has_enough_data_to_demo_every_feature(seeded):
    counts = {table: scalar(seeded, f"SELECT COUNT(*) FROM {table}") for table in (
        "users", "buyers", "sellers", "stores", "products", "orders", "order_items",
        "promotions", "reviews", "item_requests", "billing", "payments", "deliveries",
    )}
    assert counts["users"] >= 20
    assert counts["stores"] >= 8
    assert counts["products"] >= 50
    assert counts["orders"] >= 40
    assert counts["order_items"] >= 60
    assert counts["promotions"] >= 10
    assert counts["reviews"] >= 15
    assert counts["item_requests"] >= 10
    # Every order has a payment and a pickup record.
    assert counts["payments"] == counts["deliveries"] == counts["orders"]


def test_seed_covers_every_category_status_and_location(seeded):
    assert {r["category"] for r in rows(seeded, "SELECT DISTINCT category FROM products")} == {
        "Vegetables", "Fruit", "Bakery", "Preserves"}
    assert {r["status"] for r in rows(seeded, "SELECT DISTINCT status FROM orders")} == {
        "reserved", "completed", "cancelled", "expired", "payment-failed"}
    assert {r["status"] for r in rows(seeded, "SELECT DISTINCT status FROM item_requests")} == {
        "open", "fulfilled", "cancelled"}
    assert {r["status"] for r in rows(seeded, "SELECT DISTINCT status FROM payments")} == {
        "paid", "declined", "refunded", "pay_at_pickup"}
    cities = rows(seeded, """
        SELECT DISTINCT a.city FROM stores s JOIN addresses a ON a.id = s.address_id
        WHERE s.is_active = TRUE
    """)
    assert len(cities) >= 6
    # Orders are spread over several weeks, so the reports have history to show.
    oldest = scalar(seeded, "SELECT MIN(created_at) FROM orders")
    assert datetime.now(timezone.utc).replace(tzinfo=None) - oldest > timedelta(days=30)


def test_no_order_is_left_waiting_for_an_event(seeded):
    # Seeding publishes no events, so a "placed" order would never be processed.
    assert scalar(seeded, "SELECT COUNT(*) FROM orders WHERE status = 'placed'") == 0


# --- Consistency, as if the data had been created through the app ----------------------

def test_order_totals_match_their_items(seeded):
    for order in rows(seeded, "SELECT id, total_amount FROM orders"):
        items = rows(seeded, "SELECT quantity, unit_price FROM order_items WHERE order_id = :id",
                     id=order["id"])
        assert items, f"order {order['id']} has no items"
        expected = sum((i["quantity"] * i["unit_price"]).quantize(Decimal("0.01"), ROUND_HALF_UP)
                       for i in items)
        assert order["total_amount"] == expected, order["id"]


def test_order_items_come_from_the_order_store(seeded):
    assert scalar(seeded, """
        SELECT COUNT(*) FROM order_items oi
        JOIN orders o ON o.id = oi.order_id
        JOIN products p ON p.id = oi.product_id
        JOIN listings l ON l.id = p.listing_id
        WHERE l.store_id <> o.store_id
    """) == 0


def test_reserved_stock_matches_the_reserved_orders(seeded):
    held = {r["product_id"]: r["quantity"] for r in rows(seeded, """
        SELECT oi.product_id, SUM(oi.quantity) AS quantity
        FROM order_items oi JOIN orders o ON o.id = oi.order_id
        WHERE o.status = 'reserved' GROUP BY oi.product_id
    """)}
    for stock in rows(seeded, "SELECT product_id, quantity_available, quantity_reserved FROM inventory"):
        assert stock["quantity_reserved"] == held.get(stock["product_id"], 0), stock["product_id"]
        assert stock["quantity_available"] >= 0
    # Only reserved orders hold stock, and their reservations have not expired yet.
    for order in rows(seeded, "SELECT status, stock_reserved, reservation_expires_at FROM orders"):
        assert bool(order["stock_reserved"]) == (order["status"] == "reserved")
        if order["status"] == "reserved":
            assert order["reservation_expires_at"] > datetime.now(timezone.utc).replace(tzinfo=None)


def test_every_completed_order_has_one_receipt_and_was_picked_up(seeded):
    completed = rows(seeded, """
        SELECT o.id, o.total_amount, b.total_amount AS receipt_total, d.picked_up_at
        FROM orders o
        LEFT JOIN billing b ON b.order_id = o.id
        LEFT JOIN deliveries d ON d.order_id = o.id
        WHERE o.status = 'completed'
    """)
    assert len(completed) >= 25
    for order in completed:
        assert order["receipt_total"] == order["total_amount"], order["id"]
        assert order["picked_up_at"] is not None, order["id"]
    assert scalar(seeded, """
        SELECT COUNT(*) FROM billing b JOIN orders o ON o.id = b.order_id WHERE o.status <> 'completed'
    """) == 0
    assert scalar(seeded, """
        SELECT COUNT(*) FROM deliveries d JOIN orders o ON o.id = d.order_id
        WHERE o.status <> 'completed' AND d.picked_up_at IS NOT NULL
    """) == 0


def test_payments_match_the_order_status(seeded):
    allowed = {
        "completed": {"paid", "pay_at_pickup"},
        "reserved": {"paid", "pay_at_pickup"},
        "cancelled": {"refunded", "cancelled", "pay_at_pickup"},
        "expired": {"refunded", "pay_at_pickup"},
        "payment-failed": {"declined"},
    }
    for p in rows(seeded, """
        SELECT o.id, o.status AS order_status, p.method, p.status, p.card_last4,
               p.gateway_token, p.failure_reason
        FROM orders o JOIN payments p ON p.order_id = o.id
    """):
        assert p["status"] in allowed[p["order_status"]], p["id"]
        if p["method"] == "card":
            assert p["card_last4"] and p["gateway_token"]
            assert (p["status"] == "declined") == (p["failure_reason"] is not None)
        else:
            assert p["status"] == "pay_at_pickup" and p["card_last4"] is None
    # Only the last four digits are kept.
    assert scalar(seeded, "SELECT MAX(LENGTH(card_last4)) FROM payments") == 4


def test_reviews_are_for_completed_orders(seeded):
    reviews = rows(seeded, """
        SELECT r.order_id, r.rating, r.created_at, o.status, o.created_at AS ordered_at
        FROM reviews r JOIN orders o ON o.id = r.order_id
    """)
    assert len(reviews) == scalar(seeded, "SELECT COUNT(*) FROM reviews")
    for review in reviews:
        assert 1 <= review["rating"] <= 5
        assert review["status"] == "completed", review["order_id"]
        assert review["created_at"] > review["ordered_at"], review["order_id"]
    # Some buyers reviewed more than one order from the same store.
    assert scalar(seeded, """
        SELECT COUNT(*) FROM (
            SELECT o.buyer_user_id, o.store_id FROM reviews r JOIN orders o ON o.id = r.order_id
            GROUP BY o.buyer_user_id, o.store_id HAVING COUNT(*) > 1
        ) repeat_reviewers
    """) >= 1


def test_best_before_dates_are_relative_to_today(seeded):
    today = market_today()
    active = rows(seeded, """
        SELECT p.id, p.best_before FROM products p
        JOIN listings l ON l.id = p.listing_id JOIN stores s ON s.id = l.store_id
        WHERE p.is_active AND l.is_active AND s.is_active AND p.best_before IS NOT NULL
    """)
    # The seed's dates are relative to the UTC date; today is the market's (Edmonton) date,
    # which can be a day behind in the evening. Either way the past-dated product is
    # before today and the rest are today or later.
    upcoming = [p for p in active if p["best_before"] >= today]
    # All but the one deliberately past-dated product are still sellable...
    assert len(upcoming) == len(active) - 1
    # ...and a few are best before about tomorrow, so the worker warns their sellers.
    assert sum(1 for p in active if p["best_before"] <= today + timedelta(days=2)) >= 3


# --- Through the app ----------------------------------------------------------------------

def test_every_account_uses_the_demo_password(seeded):
    users = rows(seeded, "SELECT username, password_hash, is_active FROM users")
    assert all(verify_password(DEMO_PASSWORD, u["password_hash"]) for u in users)
    inactive = [u["username"] for u in users if not u["is_active"]]
    assert inactive == ["former_buyer"]


def test_demo_accounts_can_log_in_and_see_their_data(seeded):
    client = TestClient(app)

    def login(username):
        response = client.post("/api/auth/login", json={"username": username, "password": DEMO_PASSWORD})
        assert response.status_code == 200, response.text
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    buyer = login("demo_alex")
    orders = client.get("/api/orders", headers=buyer).json()
    assert len(orders) >= 5
    assert all(o["payment"] is not None and o["delivery"] is not None for o in orders)
    completed = next(o for o in orders if o["status"] == "completed")
    receipt = client.get(f"/api/orders/{completed['orderId']}/receipt", headers=buyer)
    assert receipt.status_code == 200
    assert receipt.json()["totalAmount"] == completed["totalAmount"]

    seller = login("demo_garden")
    assert len(client.get("/api/orders", headers=seller).json()) >= 5

    admin = login("demo_admin")
    assert len(client.get("/api/admin/orders", headers=admin).json()) >= 40
    assert client.post("/api/auth/login", json={"username": "former_buyer", "password": DEMO_PASSWORD}).status_code == 401


def test_marketplace_shows_only_what_buyers_can_order(seeded):
    client = TestClient(app)
    page = client.get("/api/products/catalog?pageSize=100").json()
    names = {p["name"] for p in page["items"]}

    assert page["total"] >= 45
    # Hidden: past best-before, inactive listing, closed store, inactive product, sold out.
    assert not names & {"Raisin Bread", "Gingerbread Cookies", "Downtown Bagels", "Cinnamon Buns", "Plums"}
    assert sum(1 for p in page["items"] if p["onSale"]) >= 8
    assert len({(p["store"]["city"]) for p in page["items"]}) >= 6
