# Order endpoints
from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import get_bus
from app.events.bus import EventBus
from app.schemas.orders import Order, OrderCreate
from app.services import orders as orders_service
from app.services.errors import NotFoundError, ForbiddenError, BadRequestError
from app.core.security import get_current_buyer, get_current_market_user

router = APIRouter(prefix="/api/orders", tags=["Orders"])


# 202 Accepted: the order is saved, but processing continues in the background.
# The order starts as "placed"; poll GET /api/orders/{id} to see it become
# "reserved" or "cancelled" once the inventory consumer has handled OrderPlaced.
@router.post("", status_code=202, response_model=Order)
def place_order(data: OrderCreate, user: dict = Depends(get_current_buyer), bus: EventBus = Depends(get_bus)):
    try:
        return orders_service.place_order(data, bus, user)
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error))
    except BadRequestError as error:
        raise HTTPException(status_code=400, detail=str(error))

@router.get("", response_model=list[Order])
def list_orders(user: dict = Depends(get_current_market_user)):
    return orders_service.list_orders(user)


@router.get("/{order_id}", response_model=Order)
def get_order(order_id: int, user: dict = Depends(get_current_market_user)):
    try:
        return orders_service.get_order(order_id, user)
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error))
    except ForbiddenError as error:
        raise HTTPException(status_code=403, detail=str(error))
