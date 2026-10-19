# Order endpoints
from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import get_bus
from app.events.bus import EventBus
from app.schemas.orders import Order, OrderCreate
from app.services import orders as orders_service
from app.services.errors import NotFoundError

router = APIRouter(prefix="/api/orders", tags=["Orders"])


# 202 Accepted: the order is saved, but processing continues in the background.
# The order starts as "placed"; poll GET /api/orders/{id} to see it become
# "reserved" or "cancelled" once the inventory consumer has handled OrderPlaced.
@router.post("", status_code=202, response_model=Order)
def place_order(data: OrderCreate, bus: EventBus = Depends(get_bus)):
    try:
        return orders_service.place_order(data, bus)
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error))


@router.get("", response_model=list[Order])
def list_orders():
    return orders_service.list_orders()


@router.get("/{order_id}", response_model=Order)
def get_order(order_id: int):
    try:
        return orders_service.get_order(order_id)
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error))
