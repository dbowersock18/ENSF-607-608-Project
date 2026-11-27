# Inventory consumer
# Keeps the inventory table in step with each order:
#   OrderPlaced    -> reserve stock, then publish the outcome:
#                       enough stock -> order "reserved",  publishes OrderReserved
#                       not enough   -> order "cancelled", publishes OrderRejected
#   OrderCompleted -> remove the reserved stock (it has been picked up)
#   OrderCancelled -> return the reserved stock to available
#   OrderExpired   -> return the reserved stock to available (not picked up in time)
#   PaymentFailed  -> return the reserved stock to available (the card was declined)
#
# orders.stock_reserved records whether an order is holding reserved stock. Each handler
# checks and updates it in the same transaction as the stock, so stock is reserved and
# released exactly once per order, even if RabbitMQ delivers an event twice.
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

        # Only act on orders still "placed". This skips redelivered events, and orders
        # the buyer or seller cancelled before this event was processed.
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
            orders_repo.set_stock_reserved(connection, order_id, True)
            orders_repo.set_reservation_expiry(connection, order_id)

            outcome = Event(name=EventName.ORDER_RESERVED, payload=event.payload)
        else:
            orders_repo.update_status(connection, order_id, "cancelled", reason)
            outcome = Event(name=EventName.ORDER_REJECTED, payload={**event.payload, "reason": reason})

    # Publish after the commit, so the next consumers see the new order status.
    bus.publish(outcome)


def remove_completed_stock(event: Event, bus: EventBus) -> None:
    # OrderCompleted: the buyer has the goods, so the reserved quantity leaves the inventory.
    settle_reserved_stock(event.payload["order_id"], inventory_repo.remove_reserved_stock)


def release_cancelled_stock(event: Event, bus: EventBus) -> None:
    # OrderCancelled: the goods go back on sale.
    settle_reserved_stock(event.payload["order_id"], inventory_repo.release_reserved_stock)


def release_expired_stock(event: Event, bus: EventBus) -> None:
    # OrderExpired: the reservation ran out, so the goods go back on sale for other buyers.
    settle_reserved_stock(event.payload["order_id"], inventory_repo.release_reserved_stock)


def release_unpaid_stock(event: Event, bus: EventBus) -> None:
    # PaymentFailed: the card was declined, so the goods go back on sale.
    settle_reserved_stock(event.payload["order_id"], inventory_repo.release_reserved_stock)


def settle_reserved_stock(order_id, update_inventory) -> None:
    with engine.begin() as connection:
        order = orders_repo.get_order(connection, order_id, lock=True)

        # Nothing to do if the order never reserved stock (e.g. cancelled while "placed"),
        # or if this event was already handled.
        if order is None or not order["stock_reserved"]:
            return

        for item in orders_repo.get_items(connection, order_id):
            # Fails if the inventory holds less reserved stock than the order. Raising rolls
            # back the whole transaction, so the order keeps its reservation and the worker
            # logs the problem instead of silently losing stock.
            if not update_inventory(connection, item["product_id"], item["quantity"]):
                raise RuntimeError(
                    f"Order {order_id}: product {item['product_id']} has less reserved stock than the order"
                )

        orders_repo.set_stock_reserved(connection, order_id, False)

