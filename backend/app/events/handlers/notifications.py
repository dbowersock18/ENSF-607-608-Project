# Notification consumer
# Turns events into messages that the frontend shows in its notification feed.
from decimal import Decimal

from app.core.db import engine
from app.events.bus import EventBus
from app.events.definitions import Event, EventName
from app.repositories import notifications as notifications_repo


def amount(value) -> str:
    # "2.000" -> "2", "1.500" -> "1.5"
    text = f"{Decimal(value):f}"
    return text.rstrip("0").rstrip(".") if "." in text else text


def build_message(event: Event) -> tuple[str, str]:
    # Returns (message, severity). Severity values match the frontend's Severity type.
    p = event.payload
    if event.name == EventName.LISTING_CREATED:
        return (
            f"New listing: {amount(p['quantity'])} {p['unit']} of {p['product']} "
            f"at ${p['price']} per {p['unit']}.",
            "neutral",
        )
    if event.name == EventName.ORDER_PLACED:
        return (
            f"{p['buyer_name']} placed order #{p['order_id']} for "
            f"{amount(p['quantity'])} {p['unit']} of {p['product']}.",
            "neutral",
        )
    if event.name == EventName.ORDER_RESERVED:
        return f"Stock reserved for order #{p['order_id']}.", "good"
    if event.name == EventName.ORDER_REJECTED:
        return f"Order #{p['order_id']} was cancelled: {p['reason']}.", "warning"
    raise ValueError(f"No notification message for {event.name}")


def create_notification(event: Event, bus: EventBus) -> None:
    message, severity = build_message(event)
    with engine.begin() as connection:
        notifications_repo.insert_notification(connection, event.name, message, severity)
