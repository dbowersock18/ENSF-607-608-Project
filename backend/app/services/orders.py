# Order business logic
from decimal import Decimal, ROUND_HALF_UP
from app.core.db import engine
from app.events.bus import EventBus
from app.events.definitions import Event, EventName
from app.repositories import products as products_repo
from app.repositories import stores as stores_repo
from app.repositories import orders as orders_repo
from app.schemas.orders import OrderCreate
from app.services.errors import NotFoundError, ForbiddenError, BadRequestError


# This function is used to add items to an order.
def add_items(connection, order):
    order["items"] = orders_repo.get_items(connection, order["id"])
    return order


def place_order(data: OrderCreate, bus: EventBus, user):
    # Record the order as "placed". Stock is not checked here: the inventory consumer
    # handles the OrderPlaced event and decides whether the order can be reserved.
    with engine.begin() as connection:
        if not orders_repo.buyer_exists(connection, user["id"]):
            raise NotFoundError("Buyer not found")

        # Lock the store while checking it so deactivation cannot overlap the insert.
        store = stores_repo.get_store_for_update(connection, data.store_id)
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
            if product["store_id"] != data.store_id:
                raise BadRequestError(f"Product {item.product_id} does not belong to store {data.store_id}")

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
            connection, user["id"], data.store_id,
            user["username"], total_amount,
        )

        for item in order_items:
            orders_repo.insert_item(
                connection, order_id, item["product_id"], item["product_name"],
                item["quantity"], item["unit_price"], item["unit"],
            )

        order = orders_repo.get_order(connection, order_id)
        add_items(connection, order)

    bus.publish(Event(
        name=EventName.ORDER_PLACED,
        payload={
            "order_id": order_id,
            "buyer_name": user["username"],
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
        else:
            store = stores_repo.get_store(connection, order["store_id"])
            if store is None or store["seller_user_id"] != user["id"]:
                raise ForbiddenError("You do not own this order")

        return add_items(connection, order)
    
    
def list_orders(user):
    with engine.connect() as connection:
        orders = orders_repo.list_orders(connection, user["id"], user["role"])

        return [add_items(connection, order) for order in orders]
    
