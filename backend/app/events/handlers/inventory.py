# Inventory consumer
# Listens for OrderPlaced. Reserves stock for the order, then publishes the outcome:
#   enough stock -> order "reserved",  publishes OrderReserved
#   not enough   -> order "cancelled", publishes OrderRejected
from app.core.db import engine
from app.events.bus import EventBus
from app.events.definitions import Event, EventName
from app.repositories import inventory as inventory_repo
from app.repositories import orders as orders_repo


def reserve_stock(event: Event, bus: EventBus) -> None:
    order_id = event.payload["order_id"]

    # The order update and the stock update happen in one transaction: both or neither.
    with engine.begin() as connection:
        # Lock the order row so two consumers cannot process the same order at once.
        order = orders_repo.get_order(connection, order_id, lock=True)

        # RabbitMQ may deliver the same event twice. Only act on orders still "placed",
        # so stock is never taken twice for one order.
        if order is None or order["status"] != "placed":
            return

        items = orders_repo.get_items(connection, order_id)
        reason = None if items else "Order has no items"

        # Check all items before changing any stock.
        for item in items:
            stock = inventory_repo.get_inventory_for_update(connection, item["product_id"])

            if stock is None or stock["quantity_available"] < item["quantity"]:
                reason = "Not enough stock"
                break

        if reason is None:
            for item in items:
                reserved = inventory_repo.reserve_stock(connection, item["product_id"], item["quantity"])

                if not reserved:
                    raise RuntimeError("Stock reservation failed")

            orders_repo.update_status(connection, order_id, "reserved")
            outcome = Event(name=EventName.ORDER_RESERVED, payload=event.payload)
        else:
            orders_repo.update_status(connection, order_id, "cancelled", reason)
            outcome = Event(name=EventName.ORDER_REJECTED, payload={**event.payload, "reason": reason})

    # Publish after the commit, so the next consumers see the new order status.
    bus.publish(outcome)
