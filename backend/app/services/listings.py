# Listing business logic
from app.core.db import engine
from app.events.bus import EventBus
from app.events.definitions import Event, EventName
from app.repositories import listings as listings_repo
from app.schemas.listings import ListingCreate


def create_listing(data: ListingCreate, bus: EventBus):
    # Save the listing. engine.begin() commits when the block ends without an error.
    with engine.begin() as connection:
        listing_id = listings_repo.insert_listing(
            connection, data.product, data.price, data.unit, data.quantity
        )
        listing = listings_repo.get_listing(connection, listing_id)

    # Publish only after the commit, so consumers can always find the new row.
    bus.publish(Event(
        name=EventName.LISTING_CREATED,
        payload={
            "listing_id": listing_id,
            "product": listing["product"],
            "price": str(listing["price"]),
            "unit": listing["unit"],
            "quantity": str(listing["quantity"]),
        },
    ))
    return listing
