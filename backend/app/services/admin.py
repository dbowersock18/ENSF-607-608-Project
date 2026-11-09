# admin business logic
from app.core.db import engine
from app.repositories import admin as admin_repo
from app.repositories import listings as listings_repo
from app.services.errors import BadRequestError, NotFoundError


def list_users():
    with engine.connect() as connection:
        return admin_repo.list_users(connection)


def update_user_status(user_id, is_active):
    with engine.begin() as connection:
        user = admin_repo.get_user(connection, user_id, lock=True)

        if user is None:
            raise NotFoundError("User not found")

        if user["is_admin"] and not is_active:
            raise BadRequestError("Admin accounts cannot be deactivated")

        admin_repo.update_user_status(connection, user_id, is_active)

        return admin_repo.get_user(connection, user_id)


def list_listings():
    with engine.connect() as connection:
        return listings_repo.list_listings(connection, include_inactive=True)


def update_listing_status(listing_id, is_active):
    with engine.begin() as connection:
        listing = listings_repo.get_listing(connection, listing_id, lock=True)

        if listing is None:
            raise NotFoundError("Listing not found")

        listing["is_active"] = is_active
        listings_repo.update_listing(connection, listing_id, listing)

        return listings_repo.get_listing(connection, listing_id)
