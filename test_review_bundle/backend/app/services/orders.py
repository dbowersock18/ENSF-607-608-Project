# Order business logic
from app.core.db import engine
from app.events.bus import EventBus
from app.events.definitions import Event, EventName
from app.repositories import listings as listings_repo
from app.repositories import orders as orders_repo
from app.schemas.orders import OrderCreate
from app.services.errors import NotFoundError


def place_order(data: OrderCreate, bus: EventBus):
    # Record the order as "placed". Stock is not checked here: the inventory consumer
    # handles the OrderPlaced event and decides whether the order can be reserved.
    with engine.begin() as connection:
        listing = listings_repo.get_listing(connection, data.listing_id)
        if listing is None:
            raise NotFoundError(f"Listing {data.listing_id} not found")

        order_id = orders_repo.insert_order(
            connection, data.listing_id, data.buyer_name, data.quantity
        )
        order = orders_repo.get_order(connection, order_id)

    bus.publish(Event(
        name=EventName.ORDER_PLACED,
        payload={
            "order_id": order_id,
            "listing_id": data.listing_id,
            "buyer_name": data.buyer_name,
            "quantity": str(data.quantity),
            "product": listing["product"],
            "unit": listing["unit"],
        },
    ))
    return order


def get_order(order_id: int):
    with engine.connect() as connection:
        order = orders_repo.get_order(connection, order_id)
    if order is None:
        raise NotFoundError(f"Order {order_id} not found")
    return order


def list_orders():
    with engine.connect() as connection:
        return orders_repo.list_orders(connection)
