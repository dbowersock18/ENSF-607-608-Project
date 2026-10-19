# Event flow tests: publish an event -> consumers run -> check the database
from sqlalchemy import text

from app.events.definitions import Event, EventName
from app.repositories import listings as listings_repo
from app.repositories import orders as orders_repo


def create_listing_and_order(db, stock, ordered):
    # Insert a listing and a "placed" order directly, then return the OrderPlaced event
    # that the API would publish for them.
    with db.begin() as connection:
        listing_id = listings_repo.insert_listing(connection, "Tomatoes", "6.50", "kg", stock)
        order_id = orders_repo.insert_order(connection, listing_id, "Priya S.", ordered)
    return listing_id, order_id, Event(
        name=EventName.ORDER_PLACED,
        payload={
            "order_id": order_id,
            "listing_id": listing_id,
            "buyer_name": "Priya S.",
            "quantity": ordered,
            "product": "Tomatoes",
            "unit": "kg",
        },
    )


def read(db, sql, **params):
    with db.connect() as connection:
        return connection.execute(text(sql), params).scalar()


def test_order_placed_reserves_stock_when_available(db, bus):
    listing_id, order_id, event = create_listing_and_order(db, stock="10", ordered="4")

    bus.publish(event)

    assert read(db, "SELECT status FROM orders WHERE id = :id", id=order_id) == "reserved"
    assert read(db, "SELECT quantity FROM listings WHERE id = :id", id=listing_id) == 6
    assert bus.names() == ["OrderPlaced", "OrderReserved"]


def test_order_placed_is_rejected_when_stock_is_too_low(db, bus):
    listing_id, order_id, event = create_listing_and_order(db, stock="3", ordered="4")

    bus.publish(event)

    assert read(db, "SELECT status FROM orders WHERE id = :id", id=order_id) == "cancelled"
    assert read(db, "SELECT status_reason FROM orders WHERE id = :id", id=order_id) == "Not enough stock"
    # Stock is unchanged.
    assert read(db, "SELECT quantity FROM listings WHERE id = :id", id=listing_id) == 3
    assert bus.names() == ["OrderPlaced", "OrderRejected"]


def test_order_placed_delivered_twice_only_reserves_once(db, bus):
    # RabbitMQ can deliver the same message more than once.
    listing_id, order_id, event = create_listing_and_order(db, stock="10", ordered="4")

    bus.publish(event)
    bus.publish(event)

    assert read(db, "SELECT quantity FROM listings WHERE id = :id", id=listing_id) == 6
    assert bus.names().count("OrderReserved") == 1


def test_consumers_create_notifications(db, bus):
    _, order_id, event = create_listing_and_order(db, stock="10", ordered="2")

    bus.publish(event)

    with db.connect() as connection:
        rows = connection.execute(text("SELECT type, message, severity FROM notifications ORDER BY id")).all()
    assert [(row.type, row.severity) for row in rows] == [
        ("OrderPlaced", "neutral"),
        ("OrderReserved", "good"),
    ]
    assert rows[0].message == f"Priya S. placed order #{order_id} for 2 kg of Tomatoes."


def test_audit_consumer_records_every_event_once(db, bus):
    _, _, event = create_listing_and_order(db, stock="10", ordered="2")

    bus.publish(event)
    bus.publish(event)  # duplicate delivery

    assert read(db, "SELECT COUNT(*) FROM event_log") == 2  # OrderPlaced + OrderReserved
    assert read(db, "SELECT COUNT(*) FROM event_log WHERE event_id = :id", id=str(event.event_id)) == 1
