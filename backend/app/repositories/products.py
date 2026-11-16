# Product database queries
from sqlalchemy import bindparam, text


# Price after the product's active promotion, if it has one. Used for display and by
# place_order(), so buyers are charged exactly the price they were shown.
SALE_PRICE = "ROUND(p.price * (1 - COALESCE(pr.discount_percent, 0) / 100), 2)"

PRODUCT_COLUMNS = f"""
    p.id, p.listing_id, s.seller_user_id,
    p.name, p.description, p.category,
    p.price, p.unit, p.is_active, p.created_at,
    COALESCE(pr.discount_percent, 0) AS discount_percent,
    ROUND(p.price * (1 - COALESCE(pr.discount_percent, 0) / 100), 2) AS sale_price,
    i.quantity_available, i.quantity_reserved,
    l.store_id,
    l.is_active AS listing_active,
    s.is_active AS store_active
"""

# Each product has at most one promotion (promotions.product_id is unique).
PRODUCT_FROM = """
    FROM products p
    JOIN listings l ON l.id = p.listing_id
    JOIN stores s ON s.id = l.store_id
    JOIN inventory i ON i.product_id = p.id
    LEFT JOIN promotions pr ON pr.product_id = p.id AND pr.is_active = TRUE
"""

def list_products(connection, seller_user_id=None, include_inactive=False):
    conditions = []
    parameters = {}
    if not include_inactive:
        # Only include active products, listings, and stores
        conditions.extend(["p.is_active = TRUE", "l.is_active = TRUE", "s.is_active = TRUE"])
    if seller_user_id is not None:
        conditions.append("s.seller_user_id = :seller_user_id")
        parameters["seller_user_id"] = seller_user_id
    where = " WHERE " + " AND ".join(conditions) if conditions else ""
    rows = connection.execute(
        text(f"SELECT {PRODUCT_COLUMNS}" + PRODUCT_FROM + where + " ORDER BY p.id DESC"),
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

    # Allow seller to see inactive products.
    if not include_inactive:
        sql += " AND p.is_active = TRUE"

    sql += " ORDER BY p.id"
    rows = connection.execute(text(sql), {"listing_id": listing_id}).mappings().all()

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
        SELECT store_id, ROUND(AVG(rating), 1) AS rating_average, COUNT(*) AS rating_count
        FROM reviews
        GROUP BY store_id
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
        "i.quantity_available > 0",
    ]
    params = {"limit": limit, "offset": offset}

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
