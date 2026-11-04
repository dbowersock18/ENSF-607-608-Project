# Inventory consumer
# Listens for OrderPlaced. Reserves stock for the order, then publishes the outcome:
#   enough stock -> order "reserved",  publishes OrderReserved
#   not enough   -> order "cancelled", publishes OrderRejected
from app.core.db import engine
from app.events.bus import EventBus
from app.events.definitions import Event, EventName
from app.repositories import listings as listings_repo
from app.repositories import orders as orders_repo


def reserve_stock(event: Event, bus: EventBus) -> None:
    order_id = event.payload["order_id"]
    listing_id = event.payload["listing_id"]
    quantity = event.payload["quantity"]

    # The order update and the stock update happen in one transaction: both or neither.
    with engine.begin() as connection:
        # Lock the order row so two consumers cannot process the same order at once.
        order = orders_repo.get_order(connection, order_id, lock=True)

        # RabbitMQ may deliver the same event twice. Only act on orders still "placed",
        # so stock is never taken twice for one order.
        if order is None or order["status"] != "placed":
            return

        if listings_repo.reserve_stock(connection, listing_id, quantity):
            orders_repo.update_status(connection, order_id, "reserved")
            outcome = Event(name=EventName.ORDER_RESERVED, payload=event.payload)
        else:
            reason = "Not enough stock"
            orders_repo.update_status(connection, order_id, "cancelled", reason)
            outcome = Event(name=EventName.ORDER_REJECTED, payload={**event.payload, "reason": reason})

    # Publish after the commit, so the next consumers see the new order status.
    bus.publish(outcome)
