# Order business logic
from decimal import Decimal, ROUND_HALF_UP
from app.core.dates import is_past_best_before
from app.core.db import engine
from app.events.bus import EventBus
from app.events.definitions import Event, EventName
from app.repositories import billing as billing_repo
from app.repositories import products as products_repo
from app.repositories import stores as stores_repo
from app.repositories import orders as orders_repo
from app.repositories import shopping_carts as carts_repo
from app.repositories import deliveries as deliveries_repo
from app.repositories import payments as payments_repo
from app.services import payment_gateway
from app.schemas.orders import OrderCreate
from app.services.errors import BadRequestError, ConflictError, ForbiddenError, NotFoundError


PICKUP_STATUS_BY_ORDER_STATUS = {
    "placed": "pending",
    "reserved": "ready_for_pickup",
    "completed": "picked_up",
    "cancelled": "cancelled",
    # Not picked up within the reservation window; the pickup will not happen.
    "expired": "cancelled",
    "payment-failed": "cancelled",
}

# This function is used to add items to an order.
def add_items(connection, order):
    order["items"] = orders_repo.get_items(connection, order["id"])
    pickup = deliveries_repo.get_pickup(connection, order["id"])
    if pickup is not None:
        pickup["status"] = PICKUP_STATUS_BY_ORDER_STATUS[order["status"]]

    order["delivery"] = pickup
    order["payment"] = public_payment(payments_repo.get_payment(connection, order["id"]))
    return order


def public_payment(payment):
    # What buyers, sellers and admins see: never the gateway token.
    if payment is None:
        return None
    return {key: payment[key] for key in ("method", "status", "card_brand", "card_last4", "failure_reason")}


def order_payload(order, seller_user_id):
    # Shared payload for every order event. It names the buyer and the seller,
    # so the notification consumer knows who to notify.
    return {
        "order_id": order["id"],
        "buyer_user_id": order["buyer_user_id"],
        "buyer_name": order["buyer_name"],
        "store_id": order["store_id"],
        "seller_user_id": seller_user_id,
        "total_amount": str(order["total_amount"]),
    }


def order_store_id(connection, data: OrderCreate):
    # Work out which store the order is for from its products. Every item must come
    # from the same store, because each order is fulfilled by one seller.
    store_ids = set()
    for item in data.items:
        product = products_repo.get_product(connection, item.product_id)
        if product is None:
            raise NotFoundError(f"Product {item.product_id} not found")
        store_ids.add(product["store_id"])

    if len(store_ids) > 1:
        raise BadRequestError("All items in an order must come from the same store")

    store_id = store_ids.pop()
    if data.store_id is not None and data.store_id != store_id:
        raise BadRequestError(f"The products do not belong to store {data.store_id}")
    return store_id


def place_order(data: OrderCreate, bus: EventBus, user):
    # Record the order as "placed". Stock is not checked here: the inventory consumer
    # handles the OrderPlaced event and decides whether the order can be reserved.
    # Card payments are only checked here; the payment consumer charges the card once the
    # stock is reserved (see app/events/handlers/payments.py).
    payment = data.payment
    card = None
    if payment is not None and payment.method == "card":
        # Fails before anything is saved if the card details are invalid.
        card = payment_gateway.tokenize(payment.card_number, payment.expiry, payment.cvc)

    with engine.begin() as connection:
        # Cart saves and checkout share this lock so purchased items are removed safely.
        if not carts_repo.lock_buyer(connection, user["id"]):
            raise NotFoundError("Buyer not found")

        store_id = order_store_id(connection, data)

        # Lock the store while checking it so deactivation cannot overlap the insert.
        store = stores_repo.get_store_for_update(connection, store_id)
        if store is None or not store["is_active"]:
            raise NotFoundError("Store not found")

        order_items = []
        total_amount = Decimal("0.00")

        # Sort by product_id to avoid deadlocks when multiple orders are placed at the same time.
        for item in sorted(data.items, key=lambda item: item.product_id):
            product = products_repo.get_product(connection, item.product_id, lock=True)

            if product is None:
                raise NotFoundError(f"Product {item.product_id} not found")
            if (not product["is_active"]
                or not product["listing_active"]
                or not product["store_active"]):
                raise NotFoundError(f"Product {item.product_id} is inactive")
            # Checked again under the lock, in case the product moved since order_store_id().
            if product["store_id"] != store_id:
                raise BadRequestError(f"Product {item.product_id} does not belong to store {store_id}")
            # Also catches products that passed their date while sitting in a buyer's cart.
            if is_past_best_before(product["best_before"]):
                raise BadRequestError(
                    f"{product['name']} is past its best-before date and can no longer be ordered"
                )

            # Calculate the line total and round to 2 decimal places using ROUND_HALF_UP.
            line_total = (product["sale_price"] * item.quantity).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

            total_amount += line_total

            order_items.append({
                "product_id": product["id"],
                "product_name": product["name"],
                "quantity": item.quantity,
                "unit_price": product["sale_price"],
                "unit": product["unit"],
            })

        order_id = orders_repo.insert_order(
            connection, user["id"], store_id,
            user["username"], total_amount,
        )

        if not deliveries_repo.insert_pickup(connection, order_id, store_id):
            raise NotFoundError("Pickup location not found")

        for item in order_items:
            orders_repo.insert_item(
                connection, order_id, item["product_id"], item["product_name"],
                item["quantity"], item["unit_price"], item["unit"],
            )

        if card is not None:
            payments_repo.insert_payment(
                connection, order_id, "card", "pending", card.brand, card.last4, card.token,
            )
        else:
            payments_repo.insert_payment(connection, order_id, "pickup", "pay_at_pickup")

        carts_repo.remove_ordered_items(connection, user["id"], data.items)
        order = orders_repo.get_order(connection, order_id)
        add_items(connection, order)

    bus.publish(Event(
        name=EventName.ORDER_PLACED,
        payload={
            **order_payload(order, store["seller_user_id"]),
            "payment_method": "card" if card is not None else "pickup",
        },
    ))

    return order


def get_order(order_id: int, user):
    with engine.connect() as connection:
        order = orders_repo.get_order(connection, order_id)

        if order is None:
            raise NotFoundError(f"Order {order_id} not found")

        if user["role"] == "buyer":
            if order["buyer_user_id"] != user["id"]:
                raise ForbiddenError("You do not own this order")
        elif user["role"] == "seller":
            store = stores_repo.get_store(connection, order["store_id"])
            if store is None or store["seller_user_id"] != user["id"]:
                raise ForbiddenError("You do not own this order")
        elif user["role"] != "admin":
            raise ForbiddenError("Order access is not allowed")
        return add_items(connection, order)
    
    
def list_orders(user):
    with engine.connect() as connection:
        orders = orders_repo.list_orders(connection, user["id"], user["role"])

        return [add_items(connection, order) for order in orders]


def get_receipt(order_id, user):
    if user["role"] not in ("buyer", "seller"):
        raise ForbiddenError("Buyer or seller account required")

    order = get_order(order_id, user)
    if order["status"] != "completed":
        raise ConflictError("Receipts are available for completed orders only")

    with engine.connect() as connection:
        receipt = billing_repo.get_receipt(connection, order_id)
    if receipt is None:
        raise NotFoundError("Receipt not found")

    payment = order["payment"]
    if payment is None:
        payment_details = {"payment_status": "unrecorded"}
    else:
        payment_details = {
            "payment_status": "paid" if payment["method"] == "card" else "paid_at_pickup",
            "payment_method": payment["method"],
            "card_brand": payment["card_brand"],
            "card_last4": payment["card_last4"],
        }

    return {
        **receipt,
        **payment_details,
        "buyer_name": order["buyer_name"],
        "store_id": order["store_id"],
        "items": order["items"],
    }


def complete_order(order_id, user, bus: EventBus):
    # The seller hands over a reserved order. The inventory consumer then removes the
    # reserved stock when it handles OrderCompleted.
    with engine.begin() as connection:
        # Lock the order so it cannot be cancelled at the same time.
        order = orders_repo.get_order(connection, order_id, lock=True)
        if order is None:
            raise NotFoundError(f"Order {order_id} not found")

        store = stores_repo.get_store(connection, order["store_id"])
        if store is None or store["seller_user_id"] != user["id"]:
            raise ForbiddenError("You do not own this order")

        if order["status"] != "reserved":
            raise ConflictError(f"Only reserved orders can be completed; this order is {order['status']}")

        # A card order can only be handed over once the payment consumer has charged it.
        payment = payments_repo.get_payment(connection, order_id)
        if payment is not None and payment["method"] == "card" and payment["status"] != "paid":
            raise ConflictError("The card payment for this order has not gone through yet")

        if deliveries_repo.get_pickup(connection, order_id) is None:
            if not deliveries_repo.insert_pickup(connection, order_id, order["store_id"]):
                raise NotFoundError("Pickup location not found")

        orders_repo.update_status(connection, order_id, "completed")
        deliveries_repo.mark_picked_up(connection, order_id)
        # One receipt per completed order, at the saved order total.
        billing_repo.insert_receipt(connection, order_id, order["total_amount"])
        order = add_items(connection, orders_repo.get_order(connection, order_id))

    bus.publish(Event(
        name=EventName.ORDER_COMPLETED,
        payload=order_payload(order, store["seller_user_id"]),
    ))
    return order


def cancel_order(order_id, user, bus: EventBus):
    # The buyer or the seller cancels an order that is not finished yet. If the order
    # holds reserved stock, the inventory consumer returns it when it handles OrderCancelled.
    with engine.begin() as connection:
        # Lock the order so the inventory consumer cannot reserve it at the same time.
        order = orders_repo.get_order(connection, order_id, lock=True)
        if order is None:
            raise NotFoundError(f"Order {order_id} not found")

        store = stores_repo.get_store(connection, order["store_id"])
        if store is None:
            raise NotFoundError("Store not found")
        if user["role"] == "admin":
            is_owner = True
        elif user["role"] == "buyer":
            is_owner = order["buyer_user_id"] == user["id"]
        elif user["role"] == "seller":
            is_owner = store["seller_user_id"] == user["id"]
        else:
            is_owner = False   
        if not is_owner:
            raise ForbiddenError("You do not own this order")

        if order["status"] not in ("placed", "reserved"):
            raise ConflictError(f"Only placed or reserved orders can be cancelled; this order is {order['status']}")

        reason = f"Cancelled by {user['role']}"
        orders_repo.update_status(connection, order_id, "cancelled", reason)
        order = add_items(connection, orders_repo.get_order(connection, order_id))

    bus.publish(Event(
        name=EventName.ORDER_CANCELLED,
        payload={
            **order_payload(order, store["seller_user_id"]),
            "cancelled_by": user["role"],
            "reason": reason,
        },
    ))
    return order


def list_expired_reservation_ids():
    # Reserved orders whose one-hour deadline has passed. Used by the worker's expiry check.
    with engine.connect() as connection:
        return [order["id"] for order in orders_repo.get_expired_reservations(connection)]


def expire_order(order_id, bus: EventBus) -> bool:
    # A reserved order was not picked up in time. Mark it expired and publish OrderExpired;
    # the inventory consumer then returns its reserved stock so it can be sold to someone else.
    # Returns False if there was nothing to expire.
    with engine.begin() as connection:
        # Lock the order so expiry cannot overlap completion or cancellation.
        order = orders_repo.get_order(connection, order_id, lock=True)

        # Recheck under the lock: the seller may have completed it, the buyer may have
        # cancelled it, or another worker may have expired it already.
        if order is None or order["status"] != "reserved" or not order["reservation_expired"]:
            return False

        reason = "Reservation expired after one hour"
        orders_repo.update_status(connection, order_id, "expired", reason)
        store = stores_repo.get_store(connection, order["store_id"])
        order = orders_repo.get_order(connection, order_id)

    bus.publish(Event(
        name=EventName.ORDER_EXPIRED,
        payload={**order_payload(order, store["seller_user_id"]), "reason": reason},
    ))
    return True
