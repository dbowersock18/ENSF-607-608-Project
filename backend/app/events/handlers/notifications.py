# Notification consumer
# Turns events into personal messages for the users each event concerns, e.g.
#   "Hi Priya, your order (2 kg Carrots) is reserved at Prairie Garden Stand. ..."
# Every order event notifies both the buyer and the seller. Item requests notify every
# active seller. Each saved notification is then announced with a NotificationCreated
# event, which the API pushes straight to the recipient's open browser tab (app/events/push.py).
#
# Names, the store and the items are read from the database rather than the event payload,
# so messages stay correct even for events published by older versions of the code.
from dataclasses import dataclass
from decimal import Decimal

from app.core.dates import market_today
from app.core.db import engine
from app.events.bus import EventBus
from app.events.definitions import Event, EventName
from app.repositories import notifications as notifications_repo
from app.repositories import orders as orders_repo
from app.repositories import payments as payments_repo
from app.repositories import products as products_repo
from app.repositories import stores as stores_repo

# Frontend pages each kind of user is sent to.
BUYER_ORDERS = "/buyer"
SELLER_DASHBOARD = "/seller"
NEW_LISTING = "/NewListing"
MARKETPLACE = "/"


@dataclass
class Message:
    user_id: int
    title: str
    message: str
    severity: str = "neutral"  # matches the frontend's Severity type
    link: str | None = None


# Column sizes in the notifications table. MySQL rejects longer text, which would roll back
# every notification for the event, so text is shortened to fit instead.
TITLE_MAX = 120
MESSAGE_MAX = 500


def fit(text: str, limit: int) -> str:
    # Shorten text to the column size, ending in "…" when cut.
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def amount(value) -> str:
    # "2.000" -> "2", "1.500" -> "1.5"
    text = f"{Decimal(value):f}"
    return text.rstrip("0").rstrip(".") if "." in text else text


def join_words(parts: list[str]) -> str:
    # ["a"] -> "a", ["a", "b"] -> "a and b", ["a", "b", "c"] -> "a, b and c"
    if len(parts) <= 1:
        return "".join(parts)
    return ", ".join(parts[:-1]) + " and " + parts[-1]


def describe_items(items) -> str:
    # "2 kg Carrots and 1 jar Strawberry Jam"; long orders are shortened.
    parts = [f"{amount(i['quantity'])} {i['unit']} {i['product_name']}" for i in items[:3]]
    if len(items) > 3:
        parts.append(f"{len(items) - 3} more")
    return join_words(parts) or "your items"


# ---------------------------------------------------------------------------
# Order events: one message for the buyer and one for the seller.
# ---------------------------------------------------------------------------

def order_messages(event: Event, connection) -> list[Message]:
    p = event.payload
    order = orders_repo.get_order(connection, p["order_id"])
    if order is None:
        return []
    store = stores_repo.get_store(connection, order["store_id"])
    if store is None:
        return []

    buyer_id, seller_id = order["buyer_user_id"], store["seller_user_id"]
    names = notifications_repo.display_names(connection, [buyer_id, seller_id])
    buyer, seller = names.get(buyer_id, "there"), names.get(seller_id, "there")
    # The buyer is named to the seller by their own display name.
    customer = names.get(buyer_id, order["buyer_name"])
    shop = store["name"]
    items = describe_items(orders_repo.get_items(connection, order["id"]))
    total = f"${order['total_amount']}"
    number = f"#{order['id']}"
    payment = payments_repo.get_payment(connection, order["id"])
    by_card = payment is not None and payment["method"] == "card"
    card = f"{payment['card_brand'] or 'card'} ending in {payment['card_last4']}" if by_card else ""
    # Added to cancellation messages when a card payment was taken and is given back.
    refund = (f" Your payment of {total} to your {card} will be refunded."
              if by_card and payment["status"] in ("paid", "refunded") else "")

    def to_buyer(title, message, severity="neutral"):
        return Message(buyer_id, title, message, severity, BUYER_ORDERS)

    def to_seller(title, message, severity="neutral"):
        return Message(seller_id, title, message, severity, SELLER_DASHBOARD)

    if event.name == EventName.ORDER_PLACED:
        return [
            to_buyer(f"Order {number} received",
                     f"Hi {buyer}, {shop} has received your order for {items} ({total}). "
                     f"We'll confirm your items shortly."),
            to_seller(f"New order {number}",
                      f"Hi {seller}, {customer} ordered {items} from {shop} ({total}). "
                      f"We're checking your stock now."),
        ]

    if event.name == EventName.ORDER_RESERVED:
        # Card orders are confirmed once the payment goes through (PaymentSucceeded), so the
        # buyer is not told "confirmed" just before hearing the card was declined.
        if by_card:
            return []
        return [
            to_buyer(f"Order {number} confirmed",
                     f"Hi {buyer}, your order ({items}) is reserved at {shop}. "
                     f"Please pick it up within one hour.", "good"),
            to_seller(f"Order {number} ready for pickup",
                      f"Hi {seller}, stock for {customer}'s order ({items}) is reserved. "
                      f"Hand it over within one hour."),
        ]

    if event.name == EventName.PAYMENT_SUCCEEDED:
        return [
            to_buyer(f"Order {number} paid and confirmed",
                     f"Hi {buyer}, we charged {total} to your {card}. Your order ({items}) is "
                     f"reserved at {shop}. Please pick it up within one hour.", "good"),
            to_seller(f"Order {number} paid and ready for pickup",
                      f"Hi {seller}, {customer} paid {total} by card for {items}. "
                      f"Hand it over within one hour."),
        ]

    if event.name == EventName.PAYMENT_FAILED:
        reason = p.get("reason") or (payment or {}).get("failure_reason") or "card declined"
        return [
            to_buyer(f"Payment declined for order {number}",
                     f"Hi {buyer}, your {card} was declined ({reason.lower()}), so your order "
                     f"for {items} from {shop} was cancelled. Please try again with another card.",
                     "warning"),
            to_seller(f"Order {number} cancelled: payment declined",
                      f"Hi {seller}, {customer}'s card payment for {items} was declined, so the "
                      f"order was cancelled. The stock is back on sale.", "warning"),
        ]

    if event.name == EventName.ORDER_REJECTED:
        reason = p.get("reason", order["status_reason"]) or "not enough stock"
        return [
            to_buyer(f"Order {number} could not be filled",
                     f"Hi {buyer}, sorry, {shop} could not fill your order for {items}: "
                     f"{reason.lower()}.", "warning"),
            to_seller(f"Order {number} could not be filled",
                      f"Hi {seller}, {customer}'s order for {items} was cancelled: "
                      f"{reason.lower()}. Check your stock levels.", "warning"),
        ]

    if event.name == EventName.ORDER_COMPLETED:
        return [
            to_buyer(f"Order {number} complete",
                     f"Hi {buyer}, thanks for picking up {items} from {shop} and buying local!",
                     "good"),
            to_seller(f"Order {number} complete",
                      f"Hi {seller}, you handed over {customer}'s order ({items}, {total}).",
                      "good"),
        ]

    if event.name == EventName.ORDER_CANCELLED:
        cancelled_by = p.get("cancelled_by")
        if cancelled_by == "buyer":
            return [
                to_buyer(f"Order {number} cancelled",
                         f"Hi {buyer}, you cancelled your order for {items} from {shop}.{refund}"),
                to_seller(f"Order {number} cancelled by the buyer",
                          f"Hi {seller}, {customer} cancelled their order for {items}. "
                          f"Any reserved stock is back on sale.", "warning"),
            ]
        if cancelled_by == "seller":
            return [
                to_buyer(f"Order {number} cancelled by the store",
                         f"Hi {buyer}, {shop} cancelled your order for {items}.{refund}", "warning"),
                to_seller(f"Order {number} cancelled",
                          f"Hi {seller}, you cancelled {customer}'s order for {items}. "
                          f"Any reserved stock is back on sale."),
            ]
        return [
            to_buyer(f"Order {number} cancelled",
                     f"Hi {buyer}, an administrator cancelled your order for {items} from {shop}."
                     f"{refund}",
                     "warning"),
            to_seller(f"Order {number} cancelled",
                      f"Hi {seller}, an administrator cancelled {customer}'s order for {items}. "
                      f"Any reserved stock is back on sale.", "warning"),
        ]

    if event.name == EventName.ORDER_EXPIRED:
        return [
            to_buyer("Reservation expired",
                     f"Hi {buyer}, your reservation for {items} at {shop} expired before pickup, "
                     f"so the items are back on sale.{refund}", "warning"),
            to_seller(f"Order {number} not picked up",
                      f"Hi {seller}, {customer} did not pick up order {number} ({items}) within "
                      f"one hour. The stock is back on sale.", "warning"),
        ]

    return []


# ---------------------------------------------------------------------------
# Listing and item request events.
# ---------------------------------------------------------------------------

def listing_created_messages(event: Event, connection) -> list[Message]:
    p = event.payload
    store = stores_repo.get_store(connection, p["store_id"])
    if store is None:
        return []
    seller_id = store["seller_user_id"]
    seller = notifications_repo.display_names(connection, [seller_id]).get(seller_id, "there")
    products = "1 product" if p["product_count"] == 1 else f"{p['product_count']} products"
    return [
        Message(seller_id, "Your listing is live",
                f"Hi {seller}, '{p['title']}' is now live at {store['name']} with {products}. "
                f"Buyers can order it straight away.", "good", SELLER_DASHBOARD),
    ]


def item_request_created_messages(event: Event, connection) -> list[Message]:
    # Every active seller hears about the request, so whoever has surplus can list it.
    # The buyer gets a confirmation saying how many sellers were told.
    p = event.payload
    seller_ids = [s for s in stores_repo.list_active_seller_ids(connection) if s != p["buyer_user_id"]]
    names = notifications_repo.display_names(connection, [p["buyer_user_id"], *seller_ids])

    wanted = f"{amount(p['quantity'])} {p['unit']} of {p['item_name']}"
    price = f" (up to ${p['max_unit_price']} per {p['unit']})" if p.get("max_unit_price") else ""
    messages = [
        Message(seller_id, f"A buyer is looking for {p['item_name']}",
                f"Hi {names.get(seller_id, 'there')}, a buyer is looking for {wanted}{price}. "
                f"If you have some to spare, list it and they'll be told.", "neutral", NEW_LISTING)
        for seller_id in seller_ids
    ]
    sellers = "1 seller" if len(seller_ids) == 1 else f"{len(seller_ids)} sellers"
    messages.append(
        Message(p["buyer_user_id"], "Request shared",
                f"Hi {names.get(p['buyer_user_id'], 'there')}, your request for {wanted} was shared "
                f"with {sellers}. We'll let you know when a matching listing appears.",
                "good", BUYER_ORDERS)
    )
    return messages


def item_request_matched_messages(event: Event, connection) -> list[Message]:
    p = event.payload
    store = stores_repo.get_store(connection, p["store_id"])
    shop = store["name"] if store else "A seller"
    buyer = notifications_repo.display_names(connection, [p["buyer_user_id"]]).get(p["buyer_user_id"], "there")
    return [
        Message(p["buyer_user_id"], f"A match for your {p['item_name']} request",
                f"Hi {buyer}, {shop} just listed '{p['product_name']}' at ${p['price']} in "
                f"'{p['listing_title']}', which may match your request for {p['item_name']}.",
                "good", MARKETPLACE),
    ]


def product_near_best_before_messages(event: Event, connection) -> list[Message]:
    # Warn the seller that a product will soon pass its best-before date, and recommend a
    # promotion so it sells instead of going to waste. Checked again now, in case the event
    # waited in the queue: nothing is sent if the product sold out, was removed, or passed
    # its date in the meantime.
    p = event.payload
    product = products_repo.get_product(connection, p["product_id"])
    if (product is None or not product["is_active"] or not product["listing_active"]
            or not product["store_active"] or product["quantity_available"] <= 0
            or product["best_before"] is None):
        return []
    days_left = (product["best_before"] - market_today()).days
    if days_left < 0:
        return []

    store = stores_repo.get_store(connection, product["store_id"])
    seller_id = product["seller_user_id"]
    seller = notifications_repo.display_names(connection, [seller_id]).get(seller_id, "there")
    shop = store["name"] if store else "your store"
    when = relative_day(days_left)
    day = f"{product['best_before']:%b} {product['best_before'].day}"  # e.g. "Nov 27"
    stock = f"{amount(product['quantity_available'])} {product['unit']} of {product['name']}"

    if product["discount_percent"] > 0:
        advice = (f"It already has a {amount(product['discount_percent'])}% promotion; "
                  f"a bigger discount could help it sell in time.")
    else:
        advice = "Create a promotion so it sells before it goes to waste."

    return [
        Message(seller_id, f"{product['name']} is best before {when}",
                f"Hi {seller}, {stock} at {shop} is best before {when} ({day}). {advice}",
                "warning", SELLER_DASHBOARD),
    ]


def relative_day(days_left: int) -> str:
    # 0 -> "today", 1 -> "tomorrow", 3 -> "in 3 days"
    if days_left == 0:
        return "today"
    if days_left == 1:
        return "tomorrow"
    return f"in {days_left} days"


ORDER_EVENTS = {
    EventName.ORDER_PLACED, EventName.ORDER_RESERVED, EventName.ORDER_REJECTED,
    EventName.ORDER_COMPLETED, EventName.ORDER_CANCELLED, EventName.ORDER_EXPIRED,
    EventName.PAYMENT_SUCCEEDED, EventName.PAYMENT_FAILED,
}


def build_notifications(event: Event, connection) -> list[Message]:
    if event.name in ORDER_EVENTS:
        return order_messages(event, connection)
    if event.name == EventName.LISTING_CREATED:
        return listing_created_messages(event, connection)
    if event.name == EventName.ITEM_REQUEST_CREATED:
        return item_request_created_messages(event, connection)
    if event.name == EventName.ITEM_REQUEST_MATCHED:
        return item_request_matched_messages(event, connection)
    if event.name == EventName.PRODUCT_NEAR_BEST_BEFORE:
        return product_near_best_before_messages(event, connection)
    raise ValueError(f"No notification message for {event.name}")


def create_notification(event: Event, bus: EventBus) -> None:
    created = []
    with engine.begin() as connection:
        for m in build_notifications(event, connection):
            notification_id = notifications_repo.insert_notification(
                connection, event.event_id, m.user_id, event.name,
                fit(m.title, TITLE_MAX), fit(m.message, MESSAGE_MAX), m.severity, m.link,
            )
            # None means this user was already notified about this event (a redelivery).
            if notification_id is not None:
                created.append(notifications_repo.get_notification(connection, notification_id))

    # After the commit, announce each new notification so it can be pushed live.
    for notification in created:
        bus.publish(Event(
            name=EventName.NOTIFICATION_CREATED,
            payload={
                "user_id": notification["user_id"],
                "notification": {
                    **notification,
                    "created_at": notification["created_at"].isoformat(),
                    "is_read": bool(notification["is_read"]),
                },
            },
        ))
