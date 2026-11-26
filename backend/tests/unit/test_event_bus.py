# Event bus and event definition tests (no database or broker needed)
from app.events.bus import ALL_EVENTS, InMemoryEventBus, Subscription
from app.events.definitions import Event, EventName
from app.events.handlers import inventory
from app.events.handlers.notifications import amount, describe_items, join_words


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


def test_join_words_reads_naturally():
    assert join_words(["2 kg Carrots"]) == "2 kg Carrots"
    assert join_words(["a", "b"]) == "a and b"
    assert join_words(["a", "b", "c"]) == "a, b and c"


def test_long_orders_are_summarised():
    items = [{"quantity": "1.000", "unit": "kg", "product_name": name}
             for name in ["Carrots", "Kale", "Apples", "Pears", "Plums"]]

    assert describe_items(items) == "1 kg Carrots, 1 kg Kale, 1 kg Apples and 2 more"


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


def test_notification_text_is_shortened_to_fit_the_table():
    from app.events.handlers.notifications import MESSAGE_MAX, TITLE_MAX, fit

    long_name = "Heirloom " * 30  # 270 characters, longer than a title may be
    title = fit(f"{long_name} is best before tomorrow", TITLE_MAX)

    assert len(title) == TITLE_MAX
    assert title.endswith("…")
    assert fit("Order #5 complete", TITLE_MAX) == "Order #5 complete"  # short text is unchanged
    assert len(fit("x" * 900, MESSAGE_MAX)) == MESSAGE_MAX
