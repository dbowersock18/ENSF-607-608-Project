# Order endpoints
from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import get_bus
from app.events.bus import EventBus
from app.schemas.billing import Receipt
from app.schemas.orders import Order, OrderCreate
from app.services import orders as orders_service
from app.services.errors import BadRequestError, ConflictError, ForbiddenError, NotFoundError
from app.core.security import get_current_buyer, get_current_seller, get_current_user, get_current_market_user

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


@router.get("/{order_id}/receipt", response_model=Receipt)
def get_receipt(order_id: int, user: dict = Depends(get_current_user)):
    try:
        return orders_service.get_receipt(order_id, user)
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from None
    except ForbiddenError as error:
        raise HTTPException(status_code=403, detail=str(error)) from None
    except ConflictError as error:
        raise HTTPException(status_code=409, detail=str(error)) from None


# Seller hands over a reserved order. Publishes OrderCompleted; the inventory consumer
# then removes the reserved stock.
@router.post("/{order_id}/complete", response_model=Order)
def complete_order(order_id: int, user: dict = Depends(get_current_seller), bus: EventBus = Depends(get_bus)):
    return run_status_change(orders_service.complete_order, order_id, user, bus)


# Buyer or seller cancels a placed or reserved order. Publishes OrderCancelled; the
# inventory consumer then returns any reserved stock.
@router.post("/{order_id}/cancel", response_model=Order)
def cancel_order(order_id: int, user: dict = Depends(get_current_user), bus: EventBus = Depends(get_bus)):
    return run_status_change(orders_service.cancel_order, order_id, user, bus)


def run_status_change(change, order_id, user, bus):
    # Turn service errors into HTTP responses for the two status-change endpoints.
    try:
        return change(order_id, user, bus)
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error))
    except ForbiddenError as error:
        raise HTTPException(status_code=403, detail=str(error))
    except ConflictError as error:
        raise HTTPException(status_code=409, detail=str(error))
