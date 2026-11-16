# Product database queries
from sqlalchemy import text


PRODUCT_COLUMNS = """
    p.id, p.listing_id, s.seller_user_id,
    p.name, p.description, p.category,
    p.price, p.unit, p.best_before, p.is_active, p.created_at,
    0 as discount_percent,
    ROUND(p.price, 2) AS sale_price,
    i.quantity_available, i.quantity_reserved,
    l.store_id,
    l.is_active AS listing_active,
    s.is_active AS store_active
"""

PRODUCT_FROM = """
    FROM products p
    JOIN listings l ON l.id = p.listing_id
    JOIN stores s ON s.id = l.store_id
    JOIN inventory i ON i.product_id = p.id
"""
# removed this line from above
# COALESCE(pr.discount_percent, 0) AS discount_percent,
# LEFT JOIN promotions pr ON pr.product_id = p.id AND pr.is_active = TRUE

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
