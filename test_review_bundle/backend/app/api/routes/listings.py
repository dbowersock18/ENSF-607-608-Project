# Listing endpoints
from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.deps import get_bus
from app.core.security import get_current_seller
from app.events.bus import EventBus
from app.schemas.listings import Listing, ListingCreate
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
