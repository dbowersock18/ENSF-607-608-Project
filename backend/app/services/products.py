# Product business logic
from app.core.db import engine
from app.repositories import products as products_repo
from app.repositories import stores as stores_repo
from app.schemas.products import ProductCreate, ProductUpdate
from app.services.errors import ForbiddenError, NotFoundError
from app.repositories import inventory as inventory_repo
from app.repositories import listings as listings_repo


def list_products(seller_user_id=None):
    with engine.connect() as connection:
        return products_repo.list_products(connection, seller_user_id)


def list_my_products(user_id):
    with engine.connect() as connection:
        return products_repo.list_products(connection, user_id, include_inactive=True)


def get_product(product_id):
    with engine.connect() as connection:
        product = products_repo.get_product(connection, product_id)
    if (product is None 
        or not product["is_active"] 
        or not product["listing_active"]
        or not product["store_active"]):
        raise NotFoundError("Product not found")
    return product


def create_product(data: ProductCreate, user_id):
    with engine.begin() as connection:
        if not stores_repo.seller_exists(connection, user_id):
            raise NotFoundError("Seller profile not found")

        listing = listings_repo.get_listing(connection, data.listing_id, lock=True)

        if listing is None:
            raise NotFoundError("Listing not found")
        if listing["seller_user_id"] != user_id:
            raise ForbiddenError("You do not own this listing")
        if not listing["is_active"] or not listing["store_active"]:
            raise NotFoundError("Listing or store is inactive")

        product_id = products_repo.insert_product(
            connection,
            data.listing_id,
            data.name,
            data.description,
            data.category,
            data.price,
            data.unit,
            data.best_before,
        )

        inventory_repo.insert_inventory(connection, product_id, data.quantity)
        return products_repo.get_product(connection, product_id)


def owned_product(connection, product_id, user_id):
    product = products_repo.get_product(connection, product_id, lock=True)
    if product is None:
        raise NotFoundError("Product not found")
    if product["seller_user_id"] != user_id:
        raise ForbiddenError("You do not own this product")
    return product


def update_product(product_id, data: ProductUpdate, user_id):
    with engine.begin() as connection:
        product = owned_product(connection, product_id, user_id)
        product.update(data.model_dump(exclude_unset=True))
        products_repo.update_product(connection, product_id, product)
        return products_repo.get_product(connection, product_id)


def deactivate_product(product_id, user_id):
    with engine.begin() as connection:
        product = owned_product(connection, product_id, user_id)
        product["is_active"] = False
        products_repo.update_product(connection, product_id, product)
