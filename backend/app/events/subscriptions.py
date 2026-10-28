# Which consumer listens to which event
# This is the single list used by the worker (RabbitMQ) and by the tests (in-memory bus).
# To add a consumer: write the handler in app/events/handlers/, then add a line here.
#
# With RabbitMQ each handler has its own queue, so handlers run independently and in no
# guaranteed order. The in-memory bus used in tests calls them in the order listed here.
from app.events.bus import ALL_EVENTS, Subscription
from app.events.definitions import EventName
from app.events.handlers import audit_log, inventory, notifications

SUBSCRIPTIONS = [
    Subscription(ALL_EVENTS, audit_log.record_event),

    Subscription(EventName.LISTING_CREATED, notifications.create_notification),
    Subscription(EventName.ORDER_PLACED, notifications.create_notification),
    Subscription(EventName.ORDER_RESERVED, notifications.create_notification),
    Subscription(EventName.ORDER_REJECTED, notifications.create_notification),

    Subscription(EventName.ORDER_PLACED, inventory.reserve_stock),
]
