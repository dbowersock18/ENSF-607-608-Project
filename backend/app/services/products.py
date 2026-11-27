# Product business logic
from datetime import timedelta
from uuid import NAMESPACE_URL, uuid5

from app.core.config import settings
from app.core.dates import is_past_best_before, market_today
from app.core.db import engine
from app.events.bus import EventBus
from app.events.definitions import Event, EventName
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
        or not product["store_active"]
        or is_past_best_before(product["best_before"])):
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


def list_catalog(filters: dict, sort: str, page: int, page_size: int):
    # One page of products buyers can order now, with the details the marketplace shows.
    with engine.connect() as connection:
        rows, total = products_repo.search_catalog(
            connection, **filters, sort=sort,
            limit=page_size, offset=(page - 1) * page_size,
        )

    return {
        "items": [catalog_product(row) for row in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": -(-total // page_size),  # rounds up
    }


def catalog_product(row):
    # Group the flat database row into the nested shape the API returns.
    return {
        **row,
        "on_sale": row["discount_percent"] > 0,
        "listing": {"id": row["listing_id"], "title": row["listing_title"]},
        "store": {
            "id": row["store_id"], "name": row["store_name"],
            "city": row["store_city"], "province": row["store_province"],
        },
        "seller": {"user_id": row["seller_user_id"], "name": row["seller_name"]},
        "rating": {"average": row["rating_average"], "count": row["rating_count"]},
    }


# ---------------------------------------------------------------------------
# Best-before alerts (run by the worker every few minutes)
# ---------------------------------------------------------------------------

def list_products_nearing_best_before():
    # In-stock products whose best-before date is today or within
    # settings.best_before_alert_days, and whose seller has not been warned yet.
    today = market_today()
    last_day = today + timedelta(days=settings.best_before_alert_days)
    with engine.connect() as connection:
        return products_repo.list_products_nearing_best_before(connection, today, last_day)


def alert_best_before(product, bus: EventBus):
    # Event producer: publish ProductNearBestBefore for one product, then remember that its
    # seller was warned about this best-before date. The notification consumer turns the
    # event into a message recommending a promotion.
    today = market_today()
    bus.publish(Event(
        # A fixed id per product and date: if marking below fails and the product is
        # alerted again, consumers recognise the repeat and the seller is told only once.
        event_id=uuid5(NAMESPACE_URL, f"ProductNearBestBefore/{product['id']}/{product['best_before']}"),
        name=EventName.PRODUCT_NEAR_BEST_BEFORE,
        payload={
            "product_id": product["id"],
            "store_id": product["store_id"],
            "seller_user_id": product["seller_user_id"],
            "best_before": product["best_before"].isoformat(),
            "days_left": (product["best_before"] - today).days,
        },
    ))
    with engine.begin() as connection:
        products_repo.mark_best_before_alert_sent(connection, product["id"], product["best_before"])
