# Listing endpoints
from fastapi import APIRouter, Depends, HTTPException, Query, Response

from app.api.deps import get_bus
from app.core.security import get_current_seller
from app.events.bus import EventBus
from app.schemas.listings import Listing, ListingCreate, ListingUpdate
from app.services import listings as listings_service
from app.services.errors import ForbiddenError, NotFoundError

# Create a router for listing.
router = APIRouter(prefix="/api/listings", tags=["Listings"])

@router.get("", response_model=list[Listing])
def get_listings(store_id: int | None = Query(default=None, alias="storeId", gt=0)):
    return listings_service.list_listings(store_id)


@router.post("", status_code=201, response_model=Listing)
def create_listing(
    data: ListingCreate,
    user: dict = Depends(get_current_seller),
    bus: EventBus = Depends(get_bus),
):
    # Saves the listing and publishes a ListingCreated event.
    try:
        return listings_service.create_listing(data, bus, user["id"])
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from None
    except ForbiddenError as error:
        raise HTTPException(status_code=403, detail=str(error)) from None


@router.get("/mine", response_model=list[Listing])
def list_my_listings(user: dict = Depends(get_current_seller)):
    return listings_service.list_my_listings(user["id"])


@router.get("/{listing_id}", response_model=Listing)
def get_listing(listing_id: int):
    try:
        return listings_service.get_listing(listing_id)
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from None


@router.patch("/{listing_id}", response_model=Listing)
def update_listing(listing_id: int, data: ListingUpdate, user: dict = Depends(get_current_seller)):
    try:
        return listings_service.update_listing(listing_id, data, user["id"])
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from None
    except ForbiddenError as error:
        raise HTTPException(status_code=403, detail=str(error)) from None


# This endpoint deactivates a listing by setting its is_active field to False. 
@router.delete("/{listing_id}", status_code=204)
def deactivate_listing(listing_id: int, user: dict = Depends(get_current_seller)):
    try:
        listings_service.update_listing(listing_id, ListingUpdate(is_active=False), user["id"])
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from None
    except ForbiddenError as error:
        raise HTTPException(status_code=403, detail=str(error)) from None

    return Response(status_code=204)
