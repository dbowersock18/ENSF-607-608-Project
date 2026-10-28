# Tests for multiple subscribers, events with empty payloads, and preserving event order.
# These tests use the in-memory event bus and do not require MySQL or RabbitMQ.


from app.events.bus import InMemoryEventBus, Subscription
from app.events.definitions import Event, EventName


def test_multiple_subscribers_receive_the_same_event():
    received_by_first = []
    received_by_second = []

    def first_handler(event, bus):
        received_by_first.append(event.name)

    def second_handler(event, bus):
        received_by_second.append(event.name)

    bus = InMemoryEventBus([
        Subscription(EventName.ORDER_PLACED, first_handler),
        Subscription(EventName.ORDER_PLACED, second_handler),
    ])

    bus.publish(
        Event(name=EventName.ORDER_PLACED, payload={"order_id": 101})
    )

    assert received_by_first == ["OrderPlaced"]
    assert received_by_second == ["OrderPlaced"]


def test_event_with_empty_payload_survives_json_round_trip():
    original = Event(
        name=EventName.LISTING_CREATED,
        payload={},
    )

    restored = Event.from_json(original.to_json())

    assert restored == original
    assert restored.payload == {}


def test_event_history_preserves_publication_order():
    bus = InMemoryEventBus([])

    bus.publish(
        Event(name=EventName.ORDER_PLACED, payload={"order_id": 1})
    )
    bus.publish(
        Event(name=EventName.LISTING_CREATED, payload={"listing_id": 2})
    )
    bus.publish(
        Event(name=EventName.ORDER_PLACED, payload={"order_id": 3})
    )

    assert bus.names() == [
        "OrderPlaced",
        "ListingCreated",
        "OrderPlaced",
    ]