# Which consumer listens to which event
# This is the single list used by the worker (RabbitMQ) and by the tests (in-memory bus).
# To add a consumer: write the handler in app/events/handlers/, then add a line here.
#
# With RabbitMQ each handler has its own queue, so handlers run independently and in no
# guaranteed order. The in-memory bus used in tests calls them in the order listed here.
from app.events.bus import ALL_EVENTS, Subscription
from app.events.definitions import EventName
from app.events.handlers import audit_log, inventory, item_requests, notifications, payments

SUBSCRIPTIONS = [
    Subscription(ALL_EVENTS, audit_log.record_event),

    Subscription(EventName.LISTING_CREATED, notifications.create_notification),
    Subscription(EventName.ORDER_PLACED, notifications.create_notification),
    Subscription(EventName.ORDER_RESERVED, notifications.create_notification),
    Subscription(EventName.ORDER_REJECTED, notifications.create_notification),
    Subscription(EventName.ORDER_COMPLETED, notifications.create_notification),
    Subscription(EventName.ORDER_CANCELLED, notifications.create_notification),
    Subscription(EventName.ORDER_EXPIRED, notifications.create_notification),
    Subscription(EventName.ITEM_REQUEST_CREATED, notifications.create_notification),
    Subscription(EventName.ITEM_REQUEST_MATCHED, notifications.create_notification),
    Subscription(EventName.PRODUCT_NEAR_BEST_BEFORE, notifications.create_notification),
    Subscription(EventName.PAYMENT_SUCCEEDED, notifications.create_notification),
    Subscription(EventName.PAYMENT_FAILED, notifications.create_notification),

    Subscription(EventName.ORDER_PLACED, inventory.reserve_stock),
    Subscription(EventName.ORDER_COMPLETED, inventory.remove_completed_stock),
    Subscription(EventName.ORDER_CANCELLED, inventory.release_cancelled_stock),
    Subscription(EventName.ORDER_EXPIRED, inventory.release_expired_stock),
    Subscription(EventName.PAYMENT_FAILED, inventory.release_unpaid_stock),

    # Charged after the stock is reserved; refunded (or never charged) if the order is
    # cancelled or expires.
    Subscription(EventName.ORDER_RESERVED, payments.charge_reserved_order),
    Subscription(EventName.ORDER_REJECTED, payments.cancel_payment),
    Subscription(EventName.ORDER_CANCELLED, payments.cancel_payment),
    Subscription(EventName.ORDER_EXPIRED, payments.cancel_payment),

    Subscription(EventName.LISTING_CREATED, item_requests.match_new_listing),
]
