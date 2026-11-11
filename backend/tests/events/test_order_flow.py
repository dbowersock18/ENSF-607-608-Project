
# Event flow tests: publish an event -> consumers run -> check the database.

from decimal import Decimal

from sqlalchemy import text

from app.events.handlers.inventory import expire_reservation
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

    # Seller is user 1, buyer is user 2.
    assert [(row.user_id, row.type, row.severity) for row in rows] == [
        (1, "OrderPlaced", "neutral"),
        (2, "OrderPlaced", "neutral"),
        (2, "OrderReserved", "good"),
        (1, "OrderReserved", "neutral"),
    ]

    assert rows[0].message == f"New order #{order_id} from Priya S. ($13.00)."
    assert rows[2].message == f"Order #{order_id} confirmed: your items are reserved for pickup."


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

    assert read(
    db,
    "SELECT COUNT(*) FROM event_log",
) == 2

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

def test_expired_reservation_releases_stock(db, bus):
    # Create an order and reserve four units.
    _, product_id, order_id, placed = create_listing_and_order(
        db, stock=10, ordered=4
    )

    bus.publish(placed)

    # Confirm the order initially holds reserved stock.
    assert read(
        db, "SELECT status FROM orders WHERE id = :id", id=order_id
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

    # Simulate the one-hour reservation deadline having passed.
    with db.begin() as connection:
        connection.execute(
            text("""
                UPDATE orders
                SET reservation_expires_at =
                    DATE_SUB(CURRENT_TIMESTAMP, INTERVAL 1 MINUTE)
                WHERE id = :id
            """),
            {"id": order_id},
        )

    # Process the expired reservation.
    expire_reservation(order_id)

    # The order should now be expired.
    assert read(
        db, "SELECT status FROM orders WHERE id = :id", id=order_id
    ) == "expired"

    # The reservation flag should be cleared.
    assert read(
        db,
        "SELECT stock_reserved FROM orders WHERE id = :id",
        id=order_id,
    ) == 0

    # All four units should return to available inventory.
    assert read(
        db,
        "SELECT quantity_available FROM inventory WHERE product_id = :id",
        id=product_id,
    ) == 10

    assert read(
        db,
        "SELECT quantity_reserved FROM inventory WHERE product_id = :id",
        id=product_id,
    ) == 0

    # Processing the same expiry again must not release stock twice.
    expire_reservation(order_id)

    assert read(
        db,
        "SELECT quantity_available FROM inventory WHERE product_id = :id",
        id=product_id,
    ) == 10

    assert read(
        db,
        "SELECT quantity_reserved FROM inventory WHERE product_id = :id",
        id=product_id,
    ) == 0


def test_worker_processes_expired_reservations(db, bus):
    # Create an order and reserve four units.
    _, product_id, order_id, placed = create_listing_and_order(
        db, stock=10, ordered=4
    )

    bus.publish(placed)

    # Move the reservation deadline into the past.
    with db.begin() as connection:
        connection.execute(
            text("""
                UPDATE orders
                SET reservation_expires_at =
                    DATE_SUB(CURRENT_TIMESTAMP, INTERVAL 1 MINUTE)
                WHERE id = :id
            """),
            {"id": order_id},
        )

    # Confirm the worker's query can find this expired reservation.
    with db.connect() as connection:
        expired_orders = orders_repo.get_expired_reservations(connection)

    assert order_id in [order["id"] for order in expired_orders]

    # Run the worker's expiry-processing function.
    process_expired_reservations()

    # Confirm that the worker processed the order.
    assert read(
        db, "SELECT status FROM orders WHERE id = :id", id=order_id
    ) == "expired"

    assert read(
        db,
        "SELECT quantity_available FROM inventory WHERE product_id = :id",
        id=product_id,
    ) == 10

    assert read(
        db,
        "SELECT quantity_reserved FROM inventory WHERE product_id = :id",
        id=product_id,
    ) == 0
