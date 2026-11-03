# Listing business logic
from app.core.db import engine
from app.events.bus import EventBus
from app.events.definitions import Event, EventName
from app.repositories import listings as listings_repo
from app.repositories import products as products_repo
from app.repositories import stores as stores_repo
from app.repositories import inventory as inventory_repo
from app.schemas.listings import ListingCreate, ListingUpdate
from app.services.errors import ForbiddenError, NotFoundError


# This function is used to add products to a listing.
def add_products(connection, listing, include_inactive=False):
    listing["products"] = products_repo.list_listing_products(connection, listing["id"], 
                                                              include_inactive=include_inactive)

    return listing

def list_listings(store_id=None):
    with engine.connect() as connection:
        listings = listings_repo.list_listings(connection, store_id)
        return [add_products(connection, listing) for listing in listings]


def create_listing(data: ListingCreate, bus: EventBus, user_id):
    # Save the listing. engine.begin() commits when the block ends without an error.
    with engine.begin() as connection:
        # Lock the store while checking it so deactivation cannot overlap the insert.
        store = stores_repo.get_store_for_update(connection, data.store_id)
        if store is None:
            raise NotFoundError("Store not found")
        # print("CURRENT USER:", user_id)
        # print("STORE OWNER:", store["seller_user_id"])
        # print("STORE ID:", data.store_id)
        # commenting out code for now to see if it works
        if store["seller_user_id"] != user_id:
            raise ForbiddenError("You do not own this store")
        if not store["is_active"]:
            raise NotFoundError("Store is inactive")

        listing_id = listings_repo.insert_listing(connection, data.store_id, 
                                                  data.title, data.description)

        for product in data.products:
            product_id = products_repo.insert_product(
                connection, listing_id, product.name,
                product.description, product.category,
                product.price, product.unit,
            )

            inventory_repo.insert_inventory(connection, product_id, product.quantity)

        listing = listings_repo.get_listing(connection, listing_id)
        add_products(connection, listing)

    # Publish only after the commit, so consumers can always find the new row.
    bus.publish(Event(
        name=EventName.LISTING_CREATED,
        payload={
            "listing_id": listing_id,
            "store_id": data.store_id,
            "title": data.title,
            "product_count": len(data.products),
        },
    ))
    return listing


def get_listing(listing_id):
    with engine.connect() as connection:
        listing = listings_repo.get_listing(connection, listing_id)

        if (listing is None
            or not listing["is_active"]
            or not listing["store_active"]):
            raise NotFoundError("Listing not found")

        return add_products(connection, listing)


def list_my_listings(user_id):
    with engine.connect() as connection:
        listings = listings_repo.list_listings(connection, seller_user_id=user_id, include_inactive=True)

        return [add_products(connection, listing, include_inactive=True) for listing in listings]


def update_listing(listing_id, data: ListingUpdate, user_id):
    with engine.begin() as connection:
        listing = listings_repo.get_listing(connection, listing_id, lock=True)

        if listing is None:
            raise NotFoundError("Listing not found")
        if listing["seller_user_id"] != user_id:
            raise ForbiddenError("You do not own this listing")

        listing.update(data.model_dump(exclude_unset=True))

        listings_repo.update_listing(connection, listing_id, listing)
        
        listing = listings_repo.get_listing(connection, listing_id)

        return add_products(connection, listing, include_inactive=True)
