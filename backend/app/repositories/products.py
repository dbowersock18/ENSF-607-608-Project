# Product database queries
from sqlalchemy import bindparam, text

from app.core.dates import market_today


# Price after the product's active promotion, if it has one. Used for display and by
# place_order(), so buyers are charged exactly the price they were shown.
SALE_PRICE = "ROUND(p.price * (1 - COALESCE(pr.discount_percent, 0) / 100), 2)"

PRODUCT_COLUMNS = f"""
    p.id, p.listing_id, s.seller_user_id,
    p.name, p.description, p.category,
    p.price, p.unit, p.best_before, p.is_active, p.created_at,
    COALESCE(pr.discount_percent, 0) AS discount_percent,
    {SALE_PRICE} AS sale_price,
    i.quantity_available, i.quantity_reserved,
    l.store_id,
    l.is_active AS listing_active,
    s.is_active AS store_active
"""

# Buyers never see products past their best-before date (the date itself is still fine).
# Queries using this need a :today parameter: the market's local date (market_today()).
NOT_PAST_BEST_BEFORE = "(p.best_before IS NULL OR p.best_before >= :today)"

# Each product has at most one promotion (promotions.product_id is unique).
PRODUCT_FROM = """
    FROM products p
    JOIN listings l ON l.id = p.listing_id
    JOIN stores s ON s.id = l.store_id
    JOIN inventory i ON i.product_id = p.id
    LEFT JOIN promotions pr ON pr.product_id = p.id AND pr.is_active = TRUE
"""

# Product lists also show where each product can be picked up, so buyers can filter and
# sort by location. (Kept out of PRODUCT_COLUMNS so get_product(lock=True) does not lock
# address rows.)
LIST_COLUMNS = PRODUCT_COLUMNS + """,
    s.name AS store_name, a.city AS store_city, a.province AS store_province
"""
LIST_FROM = PRODUCT_FROM + """
    JOIN addresses a ON a.id = s.address_id
"""


def list_products(connection, seller_user_id=None, include_inactive=False):
    conditions = []
    parameters = {}
    if not include_inactive:
        # Only include active products, listings, and stores, not past their best-before date.
        conditions.extend(["p.is_active = TRUE", "l.is_active = TRUE", "s.is_active = TRUE",
                           NOT_PAST_BEST_BEFORE])
        parameters["today"] = market_today()
    if seller_user_id is not None:
        conditions.append("s.seller_user_id = :seller_user_id")
        parameters["seller_user_id"] = seller_user_id
    where = " WHERE " + " AND ".join(conditions) if conditions else ""
    rows = connection.execute(
        text(f"SELECT {LIST_COLUMNS}" + LIST_FROM + where + " ORDER BY p.id DESC"),
        parameters,
    ).mappings().all()
    return [dict(row) for row in rows]


def get_product(connection, product_id, lock=False):
    sql = f"SELECT {PRODUCT_COLUMNS}" + PRODUCT_FROM + " WHERE p.id = :id"
    if lock:
        sql += " FOR UPDATE"
    row = connection.execute(text(sql), {"id": product_id}).mappings().first()
    return dict(row) if row else None


def insert_product(connection, listing_id, name, description, category, price, unit, best_before=None):
    result = connection.execute(
        text("""
            INSERT INTO products (listing_id, name, description, category, price, unit, best_before)
            VALUES (:listing_id, :name, :description, :category, :price, :unit, :best_before)
        """),
        {"listing_id": listing_id, "name": name,
         "description": description, "category": category, "price": price, "unit": unit,
         "best_before": best_before},
    )
    return result.lastrowid


def update_product(connection, product_id, product):
    connection.execute(
        text("""
            UPDATE products
            SET name = :name, description = :description,
                category = :category, price = :price, unit = :unit,
                is_active = :is_active, best_before = :best_before
            WHERE id = :id
        """),
        {"id": product_id, "name": product["name"], "description": product["description"],
         "category": product["category"], "price": product["price"], "unit": product["unit"],
         "is_active": product["is_active"], "best_before": product["best_before"]},
    )

# list_listing_products retrieves all products associated with a specific listing_id.
def list_listing_products(connection, listing_id, include_inactive=False):
    sql = f"SELECT {PRODUCT_COLUMNS} " + PRODUCT_FROM + " WHERE p.listing_id = :listing_id"
    parameters = {"listing_id": listing_id}

    # Allow seller to see inactive and past-best-before products; buyers see neither.
    if not include_inactive:
        sql += f" AND p.is_active = TRUE AND {NOT_PAST_BEST_BEFORE}"
        parameters["today"] = market_today()

    sql += " ORDER BY p.id"
    rows = connection.execute(text(sql), parameters).mappings().all()

    return [dict(row) for row in rows]


# ---------------------------------------------------------------------------
# Marketplace catalog: products buyers can order right now.
# ---------------------------------------------------------------------------

# Sort options for search_catalog(). p.id is the final tie-breaker, so the order is
# stable and paging never repeats or skips a product.
CATALOG_SORTS = {
    "newest": "p.created_at DESC, p.id DESC",
    "price_asc": "sale_price ASC, p.id DESC",
    "price_desc": "sale_price DESC, p.id DESC",
    "name_asc": "p.name ASC, p.id DESC",
    "name_desc": "p.name DESC, p.id DESC",
    "discount_desc": "discount_percent DESC, p.id DESC",
    # Stores without reviews go last.
    "rating_desc": "rating_average IS NULL, rating_average DESC, p.id DESC",
}

CATALOG_FROM = PRODUCT_FROM + """
    JOIN addresses a ON a.id = s.address_id
    JOIN users u ON u.id = s.seller_user_id
    LEFT JOIN sellers se ON se.user_id = s.seller_user_id
    LEFT JOIN (
        SELECT o.store_id, ROUND(AVG(rv.rating), 1) AS rating_average, COUNT(*) AS rating_count
        FROM reviews rv
        JOIN orders o ON o.id = rv.order_id
        GROUP BY o.store_id
    ) r ON r.store_id = s.id
"""

CATALOG_COLUMNS = PRODUCT_COLUMNS + """,
    l.title AS listing_title,
    s.name AS store_name, a.city AS store_city, a.province AS store_province,
    COALESCE(NULLIF(se.display_name, ''), u.username) AS seller_name,
    r.rating_average, COALESCE(r.rating_count, 0) AS rating_count
"""


def escape_like(value: str) -> str:
    # So a search for "50%" matches the text "50%" rather than treating % as a wildcard.
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def search_catalog(connection, q=None, categories=None, store_id=None, seller_user_id=None,
                   city=None, min_price=None, max_price=None, on_sale=False,
                   sort="newest", limit=20, offset=0):
    # Returns (products on this page, total number of matching products).
    # Only products that are active, in an active listing and store, and in stock.
    conditions = [
        "p.is_active = TRUE", "l.is_active = TRUE", "s.is_active = TRUE",
        "i.quantity_available > 0", NOT_PAST_BEST_BEFORE,
    ]
    params = {"limit": limit, "offset": offset, "today": market_today()}

    if q:
        # Search the product, its listing and its store.
        conditions.append(
            "(p.name LIKE :q OR p.description LIKE :q OR l.title LIKE :q OR s.name LIKE :q)"
        )
        params["q"] = f"%{escape_like(q)}%"
    if categories:
        conditions.append("p.category IN :categories")
        params["categories"] = list(categories)
    if store_id is not None:
        conditions.append("s.id = :store_id")
        params["store_id"] = store_id
    if seller_user_id is not None:
        conditions.append("s.seller_user_id = :seller_user_id")
        params["seller_user_id"] = seller_user_id
    if city:
        conditions.append("a.city = :city")
        params["city"] = city
    # Price filters use the price the buyer would pay, after any promotion.
    if min_price is not None:
        conditions.append(f"{SALE_PRICE} >= :min_price")
        params["min_price"] = min_price
    if max_price is not None:
        conditions.append(f"{SALE_PRICE} <= :max_price")
        params["max_price"] = max_price
    if on_sale:
        conditions.append("pr.discount_percent IS NOT NULL")

    where = " WHERE " + " AND ".join(conditions)

    def query(sql):
        statement = text(sql)
        if categories:
            statement = statement.bindparams(bindparam("categories", expanding=True))
        return connection.execute(statement, params)

    total = query("SELECT COUNT(*)" + CATALOG_FROM + where).scalar()
    rows = query(
        f"SELECT {CATALOG_COLUMNS}" + CATALOG_FROM + where
        + f" ORDER BY {CATALOG_SORTS[sort]} LIMIT :limit OFFSET :offset"
    ).mappings().all()
    return [dict(row) for row in rows], total


# ---------------------------------------------------------------------------
# Best-before alerts: the worker warns sellers about products close to their date.
# ---------------------------------------------------------------------------

def list_products_nearing_best_before(connection, today, last_day):
    # Products buyers can still order whose best-before date is between today and last_day,
    # and whose seller has not been warned about that date yet. Checking the date itself
    # (not just "warned or not") means a seller who changes the date is warned again.
    rows = connection.execute(
        text("""
            SELECT p.id, p.best_before, l.store_id, s.seller_user_id
            FROM products p
            JOIN listings l ON l.id = p.listing_id
            JOIN stores s ON s.id = l.store_id
            JOIN inventory i ON i.product_id = p.id
            WHERE p.is_active = TRUE AND l.is_active = TRUE AND s.is_active = TRUE
              AND i.quantity_available > 0
              AND p.best_before BETWEEN :today AND :last_day
              AND (p.best_before_alert_for IS NULL OR p.best_before_alert_for <> p.best_before)
            ORDER BY p.best_before, p.id
        """),
        {"today": today, "last_day": last_day},
    ).mappings().all()
    return [dict(row) for row in rows]


def mark_best_before_alert_sent(connection, product_id, best_before):
    # Remember which best-before date the seller was warned about.
    connection.execute(
        text("UPDATE products SET best_before_alert_for = :best_before WHERE id = :id"),
        {"id": product_id, "best_before": best_before},
    )
