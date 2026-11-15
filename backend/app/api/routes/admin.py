# admin api endpoints
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from app.api.deps import get_bus
from app.core.security import get_current_admin
from app.events.bus import EventBus
from app.schemas.admin import AdminListing, AdminUser, StatusUpdate, AdminCreate
from app.schemas.orders import AdminOrder
from app.services import admin as admin_service
from app.services.errors import BadRequestError, ConflictError, NotFoundError, DuplicateAccountError
from app.schemas.item_requests import ItemRequest

OrderStatus = Literal["placed", "reserved", "completed", "cancelled", "expired", "payment-failed"]


router = APIRouter(prefix="/api/admin", tags=["Admin"], dependencies=[Depends(get_current_admin)],
    responses={
        401: {"description": "Invalid or expired token"},
        403: {"description": "Admin permission required"},
    },
)


@router.get("/users", response_model=list[AdminUser])
def list_users():
    return admin_service.list_users()


@router.patch("/users/{user_id}/status", response_model=AdminUser,
    responses={
        400: {"description": "Admin accounts cannot be deactivated"},
        404: {"description": "User not found"},
    },
)
def update_user_status(user_id: int, data: StatusUpdate):
    try:
        return admin_service.update_user_status(user_id, data.is_active)
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from None
    except BadRequestError as error:
        raise HTTPException(status_code=400, detail=str(error)) from None


@router.get("/listings", response_model=list[AdminListing])
def list_listings():
    return admin_service.list_listings()


@router.patch("/listings/{listing_id}/status", response_model=AdminListing,
    responses={404: {"description": "Listing not found"}},
)
def update_listing_status(listing_id: int, data: StatusUpdate):
    try:
        return admin_service.update_listing_status(listing_id, data.is_active)
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from None


@router.post("/users", response_model=AdminUser, status_code=201,
    responses={409: {"description": "Username or email is already registered"}},
)
def create_admin(data: AdminCreate):
    try:
        return admin_service.create_admin(data)
    except DuplicateAccountError as error:
        raise HTTPException(status_code=409, detail=str(error)) from None


@router.delete("/reviews/{review_id}", status_code=204,
    responses={404: {"description": "Review not found"}},
)
def delete_review(review_id: int):
    try:
        admin_service.delete_review(review_id)
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from None

    return Response(status_code=204)


@router.get("/item-requests", response_model=list[ItemRequest])
def list_item_requests():
    return admin_service.list_item_requests()


# Every order in the marketplace, newest first. All filters are optional, e.g.
# /api/admin/orders?status=reserved&storeId=3&limit=50&offset=50
@router.get("/orders", response_model=list[AdminOrder])
def list_orders(
    status: OrderStatus | None = None,
    store_id: int | None = Query(default=None, alias="storeId", gt=0),
    buyer_user_id: int | None = Query(default=None, alias="buyerUserId", gt=0),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
):
    return admin_service.list_orders(status, store_id, buyer_user_id, limit, offset)


@router.get("/orders/{order_id}", response_model=AdminOrder,
    responses={404: {"description": "Order not found"}},
)
def get_order(order_id: int):
    try:
        return admin_service.get_order(order_id)
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from None


# Cancels a placed or reserved order and publishes OrderCancelled, so any reserved
# stock goes back on sale and the buyer and seller are notified.
@router.post("/orders/{order_id}/cancel", response_model=AdminOrder,
    responses={
        404: {"description": "Order not found"},
        409: {"description": "Only placed or reserved orders can be cancelled"},
    },
)
def cancel_order(order_id: int, admin: dict = Depends(get_current_admin), bus: EventBus = Depends(get_bus)):
    try:
        return admin_service.cancel_order(order_id, admin, bus)
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from None
    except ConflictError as error:
        raise HTTPException(status_code=409, detail=str(error)) from None
