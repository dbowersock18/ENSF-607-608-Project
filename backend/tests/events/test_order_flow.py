
# Event flow tests: publish an event -> consumers run -> check the database.

from decimal import Decimal

import pytest
from sqlalchemy import text

from app.events.definitions import Event, EventName
from app.repositories import listings as listings_repo
from app.repositories import products as products_repo
from app.repositories import inventory as inventory_repo
from app.repositories import orders as orders_repo
from app.services import orders as orders_service
from worker.main import process_expired_reservations


def create_listing_and_order(db, stock, ordered):
    """Create a listing, product, inventory, order, and OrderPlaced event."""

    with db.begin() as connection:
        store_id = 1
        buyer_user_id = 2
        buyer_name = "Priya S."

        # Create a buyer for the order.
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
                VALUES (:user_id)
            """),
            {"user_id": buyer_user_id},
        )

        # Create the listing.
        listing_id = listings_repo.insert_listing(
            connection,
            store_id,
            "Fresh Tomatoes",
            "Locally grown tomatoes",
        )

        # Create the product.
        product_id = products_repo.insert_product(
            connection,
            listing_id,
            "Tomatoes",
            "Fresh locally grown tomatoes",
            "Vegetables",
            Decimal("6.50"),
            "kg",
        )

        # Create inventory for the product.
        inventory_repo.insert_inventory(
            connection,
            product_id,
            stock,
        )

        # Calculate the order total.
        total_amount = Decimal(str(ordered)) * Decimal("6.50")

        # Create the order.
        order_id = orders_repo.insert_order(
            connection,
            buyer_user_id,
            store_id,
            buyer_name,
            total_amount,
        )

        # Add the product to the order.
        orders_repo.insert_item(
            connection,
            order_id,
            product_id,
            "Tomatoes",
            ordered,
            Decimal("6.50"),
            "kg",
        )

    # Publish after the database transaction commits.
    event = Event(
        name=EventName.ORDER_PLACED,
        payload={
            "order_id": order_id,
            "buyer_user_id": buyer_user_id,
            "buyer_name": buyer_name,
            "store_id": store_id,
            "seller_user_id": 1,
            "total_amount": str(total_amount),
        },
    )

    return listing_id, product_id, order_id, event


def read(db, sql, **params):
    """Execute a query and return its first scalar result."""
    with db.connect() as connection:
        return connection.execute(text(sql), params).scalar()


def test_order_placed_reserves_stock_when_available(db, bus):
    listing_id, product_id, order_id, event = create_listing_and_order(
        db, stock=10, ordered=4
    )

    bus.publish(event)

    assert read(
        db,
        "SELECT status FROM orders WHERE id = :id",
        id=order_id,
    ) == "reserved"

    assert read(
        db,
        "SELECT quantity_available FROM inventory WHERE product_id = :id",
        id=product_id,
    ) == 6

    assert read(
        db,
        "SELECT quantity_reserved FROM inventory WHERE product_id = :id",
        id=product_id,
    ) == 4

    assert bus.names() == [
        "OrderPlaced",
        "OrderReserved",
    ]


def test_order_placed_is_rejected_when_stock_is_too_low(db, bus):
    listing_id, product_id, order_id, event = create_listing_and_order(
        db, stock=3, ordered=4
    )

    bus.publish(event)

    assert read(
        db,
        "SELECT status FROM orders WHERE id = :id",
        id=order_id,
    ) == "cancelled"

    assert read(
        db,
        "SELECT status_reason FROM orders WHERE id = :id",
        id=order_id,
    ) == "Not enough stock"

    assert read(
        db,
        "SELECT quantity_available FROM inventory WHERE product_id = :id",
        id=product_id,
    ) == 3

    assert read(
        db,
        "SELECT quantity_reserved FROM inventory WHERE product_id = :id",
        id=product_id,
    ) == 0

    assert bus.names() == [
        "OrderPlaced",
        "OrderRejected",
    ]


def test_order_placed_delivered_twice_only_reserves_once(db, bus):
    listing_id, product_id, order_id, event = create_listing_and_order(
        db, stock=10, ordered=4
    )

    bus.publish(event)
    bus.publish(event)

    assert read(
        db,
        "SELECT status FROM orders WHERE id = :id",
        id=order_id,
    ) == "reserved"

    assert read(
        db,
        "SELECT quantity_available FROM inventory WHERE product_id = :id",
        id=product_id,
    ) == 6

    assert read(
        db,
        "SELECT quantity_reserved FROM inventory WHERE product_id = :id",
        id=product_id,
    ) == 4

    assert bus.names().count("OrderReserved") == 1


def test_consumers_notify_buyer_and_seller(db, bus):
    listing_id, product_id, order_id, event = create_listing_and_order(
        db, stock=10, ordered=2
    )

    bus.publish(event)

    with db.connect() as connection:
        rows = connection.execute(
            text("""
                SELECT user_id, type, message, severity
                FROM notifications
                ORDER BY id
            """)
        ).all()

    # Seller is user 1 ("Test Seller"), buyer is user 2 ("test_buyer"); see tests/conftest.py.
    assert [(row.user_id, row.type, row.severity) for row in rows] == [
        (2, "OrderPlaced", "neutral"),
        (1, "OrderPlaced", "neutral"),
        (2, "OrderReserved", "good"),
        (1, "OrderReserved", "neutral"),
    ]

    # Personalised: greets the recipient and names the store, items and total.
    assert rows[1].message == (
        "Hi Test Seller, test_buyer ordered 2 kg Tomatoes from Test Farm Store ($13.00). "
        "We're checking your stock now."
    )
    assert rows[2].message == (
        "Hi test_buyer, your order (2 kg Tomatoes) is reserved at Test Farm Store. "
        "Please pick it up within one hour."
    )


def test_redelivered_event_does_not_duplicate_notifications(db, bus):
    _, _, _, event = create_listing_and_order(db, stock=10, ordered=2)

    bus.publish(event)
    bus.publish(event)  # duplicate delivery

    assert read(
        db,
        "SELECT COUNT(*) FROM notifications WHERE type = 'OrderPlaced'",
    ) == 2  # one for the seller, one for the buyer


def test_audit_consumer_records_every_event_once(db, bus):
    listing_id, product_id, order_id, event = create_listing_and_order(
        db, stock=10, ordered=2
    )

    bus.publish(event)
    bus.publish(event)

    # OrderPlaced and OrderReserved, plus one NotificationCreated per notification (4).
    assert read(db, "SELECT COUNT(*) FROM event_log WHERE name <> 'NotificationCreated'") == 2
    assert read(db, "SELECT COUNT(*) FROM event_log WHERE name = 'NotificationCreated'") == 4

    assert read(
        db,
        "SELECT COUNT(*) FROM event_log WHERE event_id = :id",
        id=str(event.event_id),
    ) == 1


def test_order_cancelled_before_reservation_never_takes_stock(db, bus):
    # The buyer cancels while the order is still "placed", before the inventory
    # consumer has handled OrderPlaced.
    _, product_id, order_id, placed = create_listing_and_order(db, stock=10, ordered=4)
    buyer = {"id": 2, "username": "test_buyer", "role": "buyer"}

    orders_service.cancel_order(order_id, buyer, bus)
    bus.publish(placed)  # OrderPlaced arrives late

    assert read(db, "SELECT status FROM orders WHERE id = :id", id=order_id) == "cancelled"
    assert read(db, "SELECT quantity_available FROM inventory WHERE product_id = :id", id=product_id) == 10
    assert read(db, "SELECT quantity_reserved FROM inventory WHERE product_id = :id", id=product_id) == 0
    assert "OrderReserved" not in bus.names()


def test_order_completed_delivered_twice_removes_stock_once(db, bus):
    _, product_id, order_id, placed = create_listing_and_order(db, stock=10, ordered=4)
    bus.publish(placed)
    completed = Event(name=EventName.ORDER_COMPLETED, payload=placed.payload)

    bus.publish(completed)
    bus.publish(completed)  # duplicate delivery

    assert read(db, "SELECT quantity_available FROM inventory WHERE product_id = :id", id=product_id) == 6
    assert read(db, "SELECT quantity_reserved FROM inventory WHERE product_id = :id", id=product_id) == 0

# Reservation expiry: the worker's expiry check publishes OrderExpired, and the
# consumers return the stock and notify the buyer and seller.

def make_overdue(db, order_id):
    # Simulate the one-hour reservation deadline having passed.
    with db.begin() as connection:
        connection.execute(
            text("""
                UPDATE orders
                SET reservation_expires_at = DATE_SUB(CURRENT_TIMESTAMP, INTERVAL 1 MINUTE)
                WHERE id = :id
            """),
            {"id": order_id},
        )


def add_order_for_same_buyer(db, product_id, ordered):
    # A second order from the buyer created by create_listing_and_order().
    total = Decimal(str(ordered)) * Decimal("6.50")
    with db.begin() as connection:
        order_id = orders_repo.insert_order(connection, 2, 1, "Priya S.", total)
        orders_repo.insert_item(connection, order_id, product_id, "Tomatoes", ordered, Decimal("6.50"), "kg")
    return order_id, Event(name=EventName.ORDER_PLACED, payload={
        "order_id": order_id, "buyer_user_id": 2, "buyer_name": "Priya S.",
        "store_id": 1, "seller_user_id": 1, "total_amount": str(total),
    })


def stock(db, product_id):
    with db.connect() as connection:
        row = connection.execute(
            text("SELECT quantity_available, quantity_reserved FROM inventory WHERE product_id = :id"),
            {"id": product_id},
        ).one()
    return row.quantity_available, row.quantity_reserved


def test_reserving_sets_a_one_hour_deadline(db, bus):
    _, _, order_id, placed = create_listing_and_order(db, stock=10, ordered=4)

    bus.publish(placed)

    assert read(
        db,
        "SELECT TIMESTAMPDIFF(MINUTE, reserved_at, reservation_expires_at) FROM orders WHERE id = :id",
        id=order_id,
    ) == 60


def test_expired_reservation_publishes_order_expired_and_releases_stock(db, bus):
    _, product_id, order_id, placed = create_listing_and_order(db, stock=10, ordered=4)
    bus.publish(placed)
    assert stock(db, product_id) == (6, 4)
    make_overdue(db, order_id)

    assert orders_service.expire_order(order_id, bus) is True

    assert bus.names()[-1] == "OrderExpired"
    assert read(db, "SELECT status FROM orders WHERE id = :id", id=order_id) == "expired"
    assert read(db, "SELECT stock_reserved FROM orders WHERE id = :id", id=order_id) == 0
    # All four units are back on sale.
    assert stock(db, product_id) == (10, 0)
    # The notification and audit consumers handled the event too.
    assert read(db, "SELECT COUNT(*) FROM notifications WHERE type = 'OrderExpired' AND user_id = 2") == 1
    assert read(db, "SELECT COUNT(*) FROM notifications WHERE type = 'OrderExpired' AND user_id = 1") == 1
    assert read(db, "SELECT COUNT(*) FROM event_log WHERE name = 'OrderExpired'") == 1


def test_expiring_twice_releases_stock_once(db, bus):
    _, product_id, order_id, placed = create_listing_and_order(db, stock=10, ordered=4)
    bus.publish(placed)
    make_overdue(db, order_id)
    orders_service.expire_order(order_id, bus)

    assert orders_service.expire_order(order_id, bus) is False
    assert bus.names().count("OrderExpired") == 1
    assert stock(db, product_id) == (10, 0)


def test_order_expired_delivered_twice_releases_stock_once(db, bus):
    _, product_id, order_id, placed = create_listing_and_order(db, stock=10, ordered=4)
    bus.publish(placed)
    make_overdue(db, order_id)
    orders_service.expire_order(order_id, bus)
    expired = next(e for e in bus.published if e.name == "OrderExpired")

    bus.publish(expired)  # duplicate delivery

    assert stock(db, product_id) == (10, 0)


def test_reservation_before_its_deadline_is_not_expired(db, bus):
    _, product_id, order_id, placed = create_listing_and_order(db, stock=10, ordered=4)
    bus.publish(placed)

    assert orders_service.expire_order(order_id, bus) is False
    assert read(db, "SELECT status FROM orders WHERE id = :id", id=order_id) == "reserved"
    assert stock(db, product_id) == (6, 4)


def test_worker_expires_every_overdue_reservation(db, bus):
    _, product_id, first_id, placed = create_listing_and_order(db, stock=10, ordered=4)
    second_id, second_placed = add_order_for_same_buyer(db, product_id, 2)
    bus.publish(placed)
    bus.publish(second_placed)
    make_overdue(db, first_id)
    make_overdue(db, second_id)

    assert process_expired_reservations(bus) == 2

    assert bus.names().count("OrderExpired") == 2
    assert stock(db, product_id) == (10, 0)


def test_one_failing_order_does_not_stop_the_expiry_of_others(db, bus, monkeypatch):
    _, product_id, first_id, placed = create_listing_and_order(db, stock=10, ordered=4)
    second_id, second_placed = add_order_for_same_buyer(db, product_id, 2)
    bus.publish(placed)
    bus.publish(second_placed)
    make_overdue(db, first_id)
    make_overdue(db, second_id)

    real_expire_order = orders_service.expire_order

    def expire_order_failing_for_first(order_id, bus):
        if order_id == first_id:
            raise RuntimeError("simulated failure")
        return real_expire_order(order_id, bus)

    monkeypatch.setattr(orders_service, "expire_order", expire_order_failing_for_first)

    assert process_expired_reservations(bus) == 1

    assert read(db, "SELECT status FROM orders WHERE id = :id", id=first_id) == "reserved"
    assert read(db, "SELECT status FROM orders WHERE id = :id", id=second_id) == "expired"


def test_releasing_more_stock_than_is_reserved_fails_loudly(db, bus):
    # If the inventory holds less reserved stock than the order (e.g. after a manual edit),
    # the consumer must fail and roll back, not silently clear the reservation.
    _, product_id, order_id, placed = create_listing_and_order(db, stock=10, ordered=4)
    bus.publish(placed)
    with db.begin() as connection:
        connection.execute(
            text("UPDATE inventory SET quantity_reserved = 1 WHERE product_id = :id"),
            {"id": product_id},
        )
    cancelled = Event(name=EventName.ORDER_CANCELLED, payload={**placed.payload, "cancelled_by": "buyer"})

    with pytest.raises(RuntimeError, match="less reserved stock"):
        bus.publish(cancelled)

    # Rolled back: the order still holds its reservation and the stock is untouched.
    assert read(db, "SELECT stock_reserved FROM orders WHERE id = :id", id=order_id) == 1
    assert stock(db, product_id) == (6, 1)
