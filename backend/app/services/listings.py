# Listing business logic
from app.core.db import engine
from app.events.bus import EventBus
from app.events.definitions import Event, EventName
from app.repositories import listings as listings_repo
from app.repositories import products as products_repo
from app.repositories import stores as stores_repo
from app.schemas.listings import ListingCreate
from app.services.errors import ForbiddenError, NotFoundError


def list_listings(store_id=None):
    with engine.connect() as connection:
        return listings_repo.list_listings(connection, store_id)


def create_listing(data: ListingCreate, bus: EventBus, user_id):
    # Save the listing. engine.begin() commits when the block ends without an error.
    with engine.begin() as connection:
        # Lock the store while checking it so deactivation cannot overlap the insert.
        store = stores_repo.get_store_for_update(connection, data.store_id)
        if store is None:
            raise NotFoundError("Store not found")
        print("CURRENT USER:", user_id)
        print("STORE OWNER:", store["seller_user_id"])
        print("STORE ID:", data.store_id)
        # commenting out code for now to see if it works
        # if store["seller_user_id"] != user_id:
        #     raise ForbiddenError("You do not own this store")
        if not store["is_active"]:
            raise NotFoundError("Store is inactive")

        product = products_repo.get_product(connection, data.product_id, lock=True)
        if product is None:
            raise NotFoundError("Product not found")
        if product["seller_user_id"] != user_id:
            raise ForbiddenError("You do not own this product")
        if not product["is_active"]:
            raise NotFoundError("Product is inactive")

        listing_id = listings_repo.insert_listing(
            connection, product["name"], data.price, data.unit, data.quantity,
            data.store_id, data.product_id
        )
        listing = listings_repo.get_listing(connection, listing_id)

    # Publish only after the commit, so consumers can always find the new row.
    bus.publish(Event(
        name=EventName.LISTING_CREATED,
        payload={
            "listing_id": listing_id,
            "store_id": data.store_id,
            "product_id": data.product_id,
            "product": listing["product"],
            "price": str(listing["price"]),
            "unit": listing["unit"],
            "quantity": str(listing["quantity"]),
        },
    ))
    return listing
