
# Event flow tests: publish an event -> consumers run -> check the database.

from decimal import Decimal

from sqlalchemy import text

from app.events.definitions import Event, EventName
from app.repositories import listings as listings_repo
from app.repositories import products as products_repo
from app.repositories import inventory as inventory_repo
from app.repositories import orders as orders_repo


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
            "buyer_name": buyer_name,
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


def test_consumers_create_notifications(db, bus):
    listing_id, product_id, order_id, event = create_listing_and_order(
        db, stock=10, ordered=2
    )

    bus.publish(event)

    with db.connect() as connection:
        rows = connection.execute(
            text("""
                SELECT type, message, severity
                FROM notifications
                ORDER BY id
            """)
        ).all()

    assert [(row.type, row.severity) for row in rows] == [
        ("OrderPlaced", "neutral"),
        ("OrderReserved", "good"),
    ]

    assert rows[0].message == f"Priya S. placed order #{order_id}."
    assert rows[1].message == f"Stock reserved for order #{order_id}."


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
