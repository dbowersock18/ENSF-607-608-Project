
from decimal import Decimal

from sqlalchemy import text

from app.repositories import reports


def test_marketplace_activity_repository(db):
    with db.connect() as connection:
        result = reports.get_marketplace_activity(
            connection, user_id=1, role="seller"
        )

    assert result["total_listings"] == 1
    assert result["active_listings"] == 1


def test_food_recovery_repository(db):
    with db.begin() as connection:
        connection.execute(
            text("""
                INSERT INTO users
                    (id, username, password_hash, email, role, is_active)
                VALUES
                    (2, 'test_buyer', 'test_hash',
                     'buyer@example.com', 'buyer', TRUE)
            """)
        )
        connection.execute(
            text("INSERT INTO buyers (user_id) VALUES (2)")
        )
        connection.execute(
            text("""
                INSERT INTO orders
                    (id, buyer_user_id, store_id, total_amount,
                     buyer_name, status)
                VALUES
                    (1, 2, 1, 13.00, 'Test Buyer', 'completed')
            """)
        )
        connection.execute(
            text("""
                INSERT INTO order_items
                    (order_id, product_id, product_name,
                     quantity, unit_price, unit)
                VALUES
                    (1, 1, 'Tomatoes', 2.000, 6.50, 'kg')
            """)
        )

    with db.connect() as connection:
        result = reports.get_food_recovery(
            connection, user_id=1, role="seller"
        )

    assert len(result) == 1
    assert result[0]["product_name"] == "Tomatoes"
    assert result[0]["quantity_sold"] == Decimal("2.000")


def test_inventory_utilization_repository(db):
    with db.begin() as connection:
        connection.execute(
            text("""
                INSERT INTO inventory
                    (product_id, quantity_available, quantity_reserved)
                VALUES
                    (1, 10.000, 2.000)
            """)
        )

    with db.connect() as connection:
        result = reports.get_inventory_utilization(
            connection, user_id=1, role="seller"
        )

    assert len(result) == 1
    assert result[0]["product_name"] == "Tomatoes"
    assert result[0]["quantity_available"] == Decimal("10.000")
    assert result[0]["quantity_reserved"] == Decimal("2.000")


def test_regional_impact_repository(db):
    with db.begin() as connection:
        connection.execute(
            text("""
                INSERT INTO users
                    (id, username, password_hash, email, role, is_active)
                VALUES
                    (2, 'test_buyer', 'test_hash',
                     'buyer@example.com', 'buyer', TRUE)
            """)
        )
        connection.execute(
            text("INSERT INTO buyers (user_id) VALUES (2)")
        )
        connection.execute(
            text("""
                INSERT INTO orders
                    (id, buyer_user_id, store_id, total_amount,
                     buyer_name, status)
                VALUES
                    (1, 2, 1, 13.00, 'Test Buyer', 'completed')
            """)
        )
        connection.execute(
            text("""
                INSERT INTO order_items
                    (order_id, product_id, product_name,
                     quantity, unit_price, unit)
                VALUES
                    (1, 1, 'Tomatoes', 2.000, 6.50, 'kg')
            """)
        )

    with db.connect() as connection:
        result = reports.get_regional_impact(
            connection, user_id=1, role="seller"
        )

    assert len(result) == 1
    assert result[0]["city"] == "Calgary"
    assert result[0]["province"] == "AB"
    assert result[0]["completed_orders"] == 1
    assert result[0]["stores_involved"] == 1
    assert result[0]["quantity_sold"] == Decimal("2.000")
