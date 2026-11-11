# Item request endpoints
from fastapi import APIRouter, Depends, HTTPException, Response

from app.api.deps import get_bus
from app.core.security import get_current_buyer, get_current_seller, get_current_market_user
from app.events.bus import EventBus
from app.schemas.item_requests import ItemRequest, ItemRequestCreate, ItemRequestUpdate
from app.services import item_requests as requests_service
from app.services.errors import ForbiddenError, NotFoundError

router = APIRouter(prefix="/api/item-requests", tags=["Item Requests"])


@router.get("", response_model=list[ItemRequest])
def list_open_requests(user: dict = Depends(get_current_seller)):
    return requests_service.list_open_requests()


# Register /mine before /{request_id}, as with stores and products.
@router.get("/mine", response_model=list[ItemRequest])
def list_my_requests(user: dict = Depends(get_current_buyer)):
    return requests_service.list_my_requests(user["id"])


@router.get("/{request_id}", response_model=ItemRequest)
def get_request(request_id: int, user: dict = Depends(get_current_market_user)):
    try:
        return requests_service.get_request(request_id, user)
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from None
    except ForbiddenError as error:
        raise HTTPException(status_code=403, detail=str(error)) from None


@router.post("", response_model=ItemRequest, status_code=201)
def create_request(
    data: ItemRequestCreate,
    user: dict = Depends(get_current_buyer),
    bus: EventBus = Depends(get_bus),
):
    # Saves the request and publishes ItemRequestCreated.
    try:
        return requests_service.create_request(data, user["id"], bus)
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from None


@router.patch("/{request_id}", response_model=ItemRequest)
def update_request(request_id: int, data: ItemRequestUpdate, user: dict = Depends(get_current_buyer)):
    try:
        return requests_service.update_request(request_id, data, user["id"])
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from None
    except ForbiddenError as error:
        raise HTTPException(status_code=403, detail=str(error)) from None


@router.delete("/{request_id}", status_code=204)
def cancel_request(request_id: int, user: dict = Depends(get_current_buyer)):
    try:
        requests_service.cancel_request(request_id, user["id"])
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from None
    except ForbiddenError as error:
        raise HTTPException(status_code=403, detail=str(error)) from None
    return Response(status_code=204)
