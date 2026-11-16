# admin business logic
from sqlalchemy.exc import IntegrityError
from app.core.db import engine
from app.repositories import admin as admin_repo
from app.repositories import listings as listings_repo
from app.repositories import orders as orders_repo
from app.services import orders as orders_service
from app.services.errors import BadRequestError, NotFoundError, DuplicateAccountError
from app.core.security import hash_password
from app.schemas.admin import AdminCreate
from app.repositories import reviews as reviews_repo
from app.repositories import item_requests as requests_repo


def list_item_requests():
    with engine.connect() as connection:
        return requests_repo.list_all_requests(connection)


def list_users():
    with engine.connect() as connection:
        return admin_repo.list_users(connection)


def update_user_status(user_id, is_active):
    with engine.begin() as connection:
        user = admin_repo.get_user(connection, user_id, lock=True)

        if user is None:
            raise NotFoundError("User not found")

        if user["role"] == "admin" and not is_active:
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


def create_admin(data: AdminCreate):
    # Generate the password hash.
    password_hash = hash_password(data.password)

    try:
        # Create the account and admin profile together.
        with engine.begin() as connection:
            user_id = admin_repo.insert_admin_user(
                connection,
                data.username,
                password_hash,
                data.email,
            )

            admin_repo.insert_admin_profile(connection, user_id)
            admin_repo.insert_business_profiles(connection, user_id, data.username)
            created_user = admin_repo.get_user(connection, user_id)

    except IntegrityError as error:
        # MySQL error 1062 means a duplicate unique value.
        if error.orig.args[0] == 1062:
            raise DuplicateAccountError("Username or email is already registered") from None

        raise # Raise the original exception if it is not a duplicate error.

    return created_user


def delete_review(review_id):
    with engine.begin() as connection:
        review = reviews_repo.get_review(connection, review_id, lock=True)

        if review is None:
            raise NotFoundError("Review not found")

        reviews_repo.delete_review(connection, review_id)


def list_orders(status=None, store_id=None, buyer_user_id=None, limit=100, offset=0):
    # Every order in the marketplace, newest first, with its items.
    with engine.connect() as connection:
        orders = orders_repo.list_all_orders(
            connection, status=status, store_id=store_id, buyer_user_id=buyer_user_id,
            limit=limit, offset=offset,
        )
        items = orders_repo.get_items_for_orders(connection, [order["id"] for order in orders])

    for order in orders:
        order["items"] = items[order["id"]]
    return orders


def get_order(order_id):
    # Any single order, with its items and store.
    with engine.connect() as connection:
        orders = orders_repo.list_all_orders(connection, order_id=order_id, limit=1)
        if not orders:
            raise NotFoundError(f"Order {order_id} not found")
        order = orders[0]
        order["items"] = orders_repo.get_items(connection, order_id)
    return order


def cancel_order(order_id, admin, bus):
    # Same as a buyer or seller cancelling: publishes OrderCancelled, so the inventory
    # consumer returns any reserved stock and both parties are notified.
    orders_service.cancel_order(order_id, admin, bus)
    return get_order(order_id)
