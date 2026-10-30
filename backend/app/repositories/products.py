# Product database queries
from sqlalchemy import text


PRODUCT_COLUMNS = "id, seller_user_id, name, description, category, is_active, created_at"


def list_products(connection, seller_user_id=None, include_inactive=False):
    conditions = []
    parameters = {}
    if not include_inactive:
        conditions.append("is_active = TRUE")
    if seller_user_id is not None:
        conditions.append("seller_user_id = :seller_user_id")
        parameters["seller_user_id"] = seller_user_id
    where = " WHERE " + " AND ".join(conditions) if conditions else ""
    rows = connection.execute(
        text(f"SELECT {PRODUCT_COLUMNS} FROM products" + where + " ORDER BY id DESC"),
        parameters,
    ).mappings().all()
    return [dict(row) for row in rows]


def get_product(connection, product_id, lock=False):
    sql = f"SELECT {PRODUCT_COLUMNS} FROM products WHERE id = :id"
    if lock:
        sql += " FOR UPDATE"
    row = connection.execute(text(sql), {"id": product_id}).mappings().first()
    return dict(row) if row else None


def insert_product(connection, user_id, name, description, category):
    result = connection.execute(
        text("""
            INSERT INTO products (seller_user_id, name, description, category)
            VALUES (:seller_user_id, :name, :description, :category)
        """),
        {"seller_user_id": user_id, "name": name,
         "description": description, "category": category},
    )
    return result.lastrowid


def update_product(connection, product_id, product):
    connection.execute(
        text("""
            UPDATE products
            SET name = :name, description = :description,
                category = :category, is_active = :is_active
            WHERE id = :id
        """),
        {"id": product_id, "name": product["name"], "description": product["description"],
         "category": product["category"], "is_active": product["is_active"]},
    )
