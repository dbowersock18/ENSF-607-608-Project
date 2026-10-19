# Get listings
from fastapi import APIRouter, Depends
from sqlalchemy import text

from app.api.deps import get_bus
from app.core.db import engine
from app.events.bus import EventBus
from app.schemas.listings import Listing, ListingCreate
from app.services import listings as listings_service

# Create a router for listing.
router = APIRouter(prefix="/api/listings", tags=["Listings"])

@router.get("")
def get_listings():
    # Select up to 100 listings with available stock.
    sql = text("""
        SELECT
            id,
            product,
            price,
            unit,
            quantity
        FROM listings
        WHERE quantity > 0
        ORDER BY id DESC
        LIMIT 100
    """)

    # Connect database and read the query results.
    with engine.connect() as connection:
        query_result = connection.execute(sql)
        # Map each row using column names as keys.
        mapping_result = query_result.mappings()
        # Get all rows.
        rows = mapping_result.all()

    # Convert rows to a Python dictionary.
    listings = []
    for row in rows:
        listings.append(dict(row))

    return listings


@router.post("", status_code=201, response_model=Listing)
def create_listing(data: ListingCreate, bus: EventBus = Depends(get_bus)):
    # Saves the listing and publishes a ListingCreated event.
    return listings_service.create_listing(data, bus)
