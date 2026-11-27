from app.core.db import engine
from app.repositories import shopping_carts as carts_repo
from app.schemas.shopping_carts import ShoppingCart
from app.services.errors import NotFoundError


def get_cart(buyer_id):
    with engine.connect() as connection:
        return {"items": carts_repo.list_items(connection, buyer_id)}


def save_cart(buyer_id, cart: ShoppingCart):
    with engine.begin() as connection:
        if not carts_repo.lock_buyer(connection, buyer_id):
            raise NotFoundError("Buyer profile not found")

        product_ids = [item.product_id for item in cart.items]
        if product_ids:
            missing = set(product_ids) - carts_repo.existing_product_ids(connection, product_ids)
            if missing:
                raise NotFoundError(f"Product {min(missing)} not found")

        carts_repo.ensure_cart(connection, buyer_id)
        carts_repo.replace_items(connection, buyer_id, [item.model_dump() for item in cart.items])
        return {"items": carts_repo.list_items(connection, buyer_id)}
