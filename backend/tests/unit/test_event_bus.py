# Event bus and event definition tests (no database or broker needed)
from app.events.bus import ALL_EVENTS, InMemoryEventBus, Subscription
from app.events.definitions import Event, EventName
from app.events.handlers import inventory
from app.events.handlers.notifications import amount, build_message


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


def test_order_rejected_message_includes_reason():
    event = Event(name=EventName.ORDER_REJECTED, payload={"order_id": 3, "reason": "Not enough stock"})

    message, severity = build_message(event)

    assert message == "Order #3 was cancelled: Not enough stock."
    assert severity == "warning"
