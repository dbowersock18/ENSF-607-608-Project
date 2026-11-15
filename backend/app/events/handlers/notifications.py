# Notification consumer
# Turns events into messages for the users each event concerns. The frontend shows them
# in its notification feed (GET /api/notifications returns the signed-in user's messages).
from decimal import Decimal

from app.core.db import engine
from app.events.bus import EventBus
from app.events.definitions import Event, EventName
from app.repositories import notifications as notifications_repo
from app.repositories import stores as stores_repo


def amount(value) -> str:
    # "2.000" -> "2", "1.500" -> "1.5"
    text = f"{Decimal(value):f}"
    return text.rstrip("0").rstrip(".") if "." in text else text


def build_notifications(event: Event, connection) -> list[tuple[int, str, str]]:
    # Returns one (user_id, message, severity) per recipient.
    # Severity values match the frontend's Severity type.
    p = event.payload

    if event.name == EventName.LISTING_CREATED:
        return [
            (p["seller_user_id"], f"Your listing '{p['title']}' is live with {p['product_count']} products.", "good"),
        ]

    if event.name == EventName.ORDER_PLACED:
        return [
            (p["seller_user_id"], f"New order #{p['order_id']} from {p['buyer_name']} (${p['total_amount']}).", "neutral"),
            (p["buyer_user_id"], f"Order #{p['order_id']} placed. Waiting for the store to confirm stock.", "neutral"),
        ]

    if event.name == EventName.ORDER_RESERVED:
        return [
            (p["buyer_user_id"], f"Order #{p['order_id']} confirmed: your items are reserved for pickup.", "good"),
            (p["seller_user_id"], f"Stock reserved for order #{p['order_id']}. It is ready for pickup.", "neutral"),
        ]

    if event.name == EventName.ORDER_REJECTED:
        return [
            (p["buyer_user_id"], f"Order #{p['order_id']} was cancelled: {p['reason']}.", "warning"),
            (p["seller_user_id"], f"Order #{p['order_id']} could not be filled: {p['reason']}.", "warning"),
        ]

    if event.name == EventName.ORDER_COMPLETED:
        return [
            (p["buyer_user_id"], f"Order #{p['order_id']} completed. Thank you for buying local!", "good"),
        ]

    if event.name == EventName.ORDER_CANCELLED:
        # Tell the other party; the person who cancelled already knows.
        if p["cancelled_by"] == "admin":
            message = (f"Order #{p['order_id']} was cancelled by an administrator.")
            return [(p["buyer_user_id"], message, "warning"), (p["seller_user_id"], message, "warning")]
        
        if p["cancelled_by"] == "buyer":
            return [(p["seller_user_id"], f"Order #{p['order_id']} was cancelled by the buyer.", "warning")]
        return [(p["buyer_user_id"], f"Order #{p['order_id']} was cancelled by the store.", "warning")]

    if event.name == EventName.ORDER_EXPIRED:
        return [
            (p["buyer_user_id"],
             f"Your reservation for order #{p['order_id']} expired before pickup. "
             f"The items are back on sale.", "warning"),
            (p["seller_user_id"],
             f"Order #{p['order_id']} was not picked up in time. Its stock is back on sale.", "warning"),
        ]

    if event.name == EventName.ITEM_REQUEST_CREATED:
        # Every active seller hears about it, so whoever has surplus can list it.
        message = f"A buyer is looking for {amount(p['quantity'])} {p['unit']} of {p['item_name']}."
        return [(seller_id, message, "neutral") for seller_id in stores_repo.list_active_seller_ids(connection)]

    if event.name == EventName.ITEM_REQUEST_MATCHED:
        return [
            (p["buyer_user_id"],
             f"'{p['product_name']}' in the new listing '{p['listing_title']}' may match "
             f"your request for {p['item_name']}.",
             "good"),
        ]

    raise ValueError(f"No notification message for {event.name}")


def create_notification(event: Event, bus: EventBus) -> None:
    with engine.begin() as connection:
        for user_id, message, severity in build_notifications(event, connection):
            notifications_repo.insert_notification(
                connection, event.event_id, user_id, event.name, message, severity
            )
