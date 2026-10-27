# Store endpoints
from fastapi import APIRouter, Depends, HTTPException, Query, Response

from app.core.security import get_current_seller
from app.schemas.stores import Store, StoreCreate, StoreUpdate
from app.services import stores as stores_service
from app.services.errors import ForbiddenError, NotFoundError

router = APIRouter(prefix="/api/stores", tags=["Stores"])


@router.get("", response_model=list[Store])
def list_stores(seller_user_id: int | None = Query(default=None, alias="sellerUserId", gt=0)):
    return stores_service.list_stores(seller_user_id)


# Register /mine before /{store_id} so it is not interpreted as an integer ID.
@router.get("/mine", response_model=list[Store])
def list_my_stores(user: dict = Depends(get_current_seller)):
    return stores_service.list_my_stores(user["id"])


@router.get("/{store_id}", response_model=Store)
def get_store(store_id: int):
    try:
        return stores_service.get_store(store_id)
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from None


@router.post("", response_model=Store, status_code=201)
def create_store(data: StoreCreate, user: dict = Depends(get_current_seller)):
    try:
        return stores_service.create_store(data, user["id"])
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from None


@router.patch("/{store_id}", response_model=Store)
def update_store(store_id: int, data: StoreUpdate, user: dict = Depends(get_current_seller)):
    try:
        return stores_service.update_store(store_id, data, user["id"])
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from None
    except ForbiddenError as error:
        raise HTTPException(status_code=403, detail=str(error)) from None


@router.delete("/{store_id}", status_code=204)
def deactivate_store(store_id: int, user: dict = Depends(get_current_seller)):
    try:
        stores_service.deactivate_store(store_id, user["id"])
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from None
    except ForbiddenError as error:
        raise HTTPException(status_code=403, detail=str(error)) from None
    return Response(status_code=204)
