# Store business logic
from app.core.db import engine
from app.repositories import stores as stores_repo
from app.schemas.stores import StoreCreate, StoreUpdate
from app.services.errors import ForbiddenError, NotFoundError


def list_stores(seller_user_id=None):
    with engine.connect() as connection:
        return stores_repo.list_stores(connection, seller_user_id)


def list_my_stores(user_id):
    with engine.connect() as connection:
        return stores_repo.list_stores(connection, user_id, include_inactive=True)


def get_store(store_id):
    with engine.connect() as connection:
        store = stores_repo.get_store(connection, store_id)
    if store is None or not store["is_active"]:
        raise NotFoundError("Store not found")
    return store


def create_store(data: StoreCreate, user_id):
    with engine.begin() as connection:
        if not stores_repo.seller_exists(connection, user_id):
            raise NotFoundError("Seller profile not found")
        # Each store gets its own address row, owned by the authenticated seller.
        # Updating a pickup address cannot change the seller's personal profile address.
        address_id = stores_repo.insert_address(connection, user_id, data.address.model_dump())
        store_id = stores_repo.insert_store(
            connection, user_id, data.name, data.description, address_id
        )
        return stores_repo.get_store(connection, store_id)


def owned_store(connection, store_id, user_id):
    store = stores_repo.get_store_for_update(connection, store_id)
    if store is None:
        raise NotFoundError("Store not found")
    if store["seller_user_id"] != user_id:
        raise ForbiddenError("You do not own this store")
    return store


def update_store(store_id, data: StoreUpdate, user_id):
    with engine.begin() as connection:
        store = owned_store(connection, store_id, user_id)
        changes = data.model_dump(exclude_unset=True)
        if "address" in changes:
            stores_repo.update_address(
                connection, store["address_id"], user_id, data.address.model_dump()
            )
        # Start with the saved values, then replace only fields supplied in PATCH.
        store.update(changes)
        stores_repo.update_store(connection, store_id, store)
        return stores_repo.get_store(connection, store_id)


def deactivate_store(store_id, user_id):
    with engine.begin() as connection:
        store = owned_store(connection, store_id, user_id)
        store["is_active"] = False
        stores_repo.update_store(connection, store_id, store)
