# Event bus and event definition tests (no database or broker needed)
from app.events.bus import ALL_EVENTS, InMemoryEventBus, Subscription
from app.events.definitions import Event, EventName
from app.events.handlers import inventory
from app.events.handlers.notifications import amount, build_notifications


def make_recorder():
    # A handler that remembers the events it receives.
    received = []

    def handler(event, bus):
        received.append(event.name)

    return handler, received


def test_event_is_delivered_only_to_matching_subscribers():
    order_handler, order_events = make_recorder()
    listing_handler, listing_events = make_recorder()
    bus = InMemoryEventBus([
        Subscription(EventName.ORDER_PLACED, order_handler),
        Subscription(EventName.LISTING_CREATED, listing_handler),
    ])

    bus.publish(Event(name=EventName.ORDER_PLACED, payload={}))

    assert order_events == ["OrderPlaced"]
    assert listing_events == []


def test_all_events_subscription_receives_every_event():
    handler, received = make_recorder()
    bus = InMemoryEventBus([Subscription(ALL_EVENTS, handler)])

    bus.publish(Event(name=EventName.ORDER_PLACED, payload={}))
    bus.publish(Event(name=EventName.LISTING_CREATED, payload={}))

    assert received == ["OrderPlaced", "ListingCreated"]


def test_handler_can_publish_a_follow_up_event():
    def place_to_reserved(event, bus):
        bus.publish(Event(name=EventName.ORDER_RESERVED, payload=event.payload))

    handler, received = make_recorder()
    bus = InMemoryEventBus([
        Subscription(EventName.ORDER_PLACED, place_to_reserved),
        Subscription(EventName.ORDER_RESERVED, handler),
    ])

    bus.publish(Event(name=EventName.ORDER_PLACED, payload={"order_id": 1}))

    assert received == ["OrderReserved"]
    assert bus.names() == ["OrderPlaced", "OrderReserved"]


def test_event_survives_json_round_trip():
    # This is what happens to every event sent through RabbitMQ.
    event = Event(name=EventName.ORDER_PLACED, payload={"order_id": 7, "quantity": "2.500"})

    copy = Event.from_json(event.to_json())

    assert copy == event


def test_each_handler_gets_its_own_queue():
    subscription = Subscription(EventName.ORDER_PLACED, inventory.reserve_stock)

    assert subscription.queue_name == "marketplace.inventory.reserve_stock"


def test_amount_removes_trailing_zeros():
    assert amount("2.000") == "2"
    assert amount("1.500") == "1.5"
    assert amount("10") == "10"


def order_event(name, **extra):
    payload = {"order_id": 3, "buyer_user_id": 2, "buyer_name": "Priya S.",
               "store_id": 1, "seller_user_id": 1, "total_amount": "13.00", **extra}
    return Event(name=name, payload=payload)


def test_order_rejected_notifies_buyer_and_seller_with_reason():
    event = order_event(EventName.ORDER_REJECTED, reason="Not enough stock")

    # Order events do not need the database to work out recipients.
    notifications = build_notifications(event, connection=None)

    assert notifications == [
        (2, "Order #3 was cancelled: Not enough stock.", "warning"),
        (1, "Order #3 could not be filled: Not enough stock.", "warning"),
    ]


def test_order_cancelled_notifies_only_the_other_party():
    by_buyer = build_notifications(order_event(EventName.ORDER_CANCELLED, cancelled_by="buyer"), None)
    by_seller = build_notifications(order_event(EventName.ORDER_CANCELLED, cancelled_by="seller"), None)

    assert [user_id for user_id, _, _ in by_buyer] == [1]   # the seller
    assert [user_id for user_id, _, _ in by_seller] == [2]  # the buyer


def test_reservation_times_are_sent_as_utc():
    # MySQL returns DATETIME without a time zone; the API must label it as UTC so the
    # browser's countdown is right in any time zone.
    from datetime import datetime

    from app.schemas.orders import Order

    order = Order.model_validate({
        "id": 1, "buyer_name": "Priya S.", "buyer_user_id": 2, "store_id": 1,
        "total_amount": "13.00", "items": [], "status": "reserved", "status_reason": None,
        "created_at": datetime(2026, 11, 14, 12, 0), "updated_at": datetime(2026, 11, 14, 12, 0),
        "reserved_at": datetime(2026, 11, 14, 12, 0),
        "reservation_expires_at": datetime(2026, 11, 14, 13, 0),
    })

    body = order.model_dump(mode="json", by_alias=True)
    assert body["reservationExpiresAt"] == "2026-11-14T13:00:00Z"
