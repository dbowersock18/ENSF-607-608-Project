# Promotion database queries
from sqlalchemy import text


PROMOTION_SELECT = """
    SELECT pr.id, pr.product_id, s.seller_user_id,
           pr.discount_percent, pr.is_active, pr.created_at
    FROM promotions pr
    JOIN products p ON p.id = pr.product_id
    JOIN listings l ON l.id = p.listing_id
    JOIN stores s ON s.id = l.store_id
"""


def list_promotions(connection, user_id):
    rows = connection.execute(
        text(PROMOTION_SELECT + " WHERE s.seller_user_id = :user_id ORDER BY pr.id DESC"),
        {"user_id": user_id},
    ).mappings().all()
    return [dict(row) for row in rows]


def get_promotion(connection, promotion_id, lock=False):
    sql = PROMOTION_SELECT + " WHERE pr.id = :id"
    if lock:
        sql += " FOR UPDATE"
    row = connection.execute(text(sql), {"id": promotion_id}).mappings().first()
    return dict(row) if row else None


def get_product_promotion(connection, product_id):
    # Called after locking the product, so concurrent creation is serialized.
    return connection.execute(
        text("SELECT id FROM promotions WHERE product_id = :product_id FOR UPDATE"),
        {"product_id": product_id},
    ).first()


def insert_promotion(connection, product_id, discount_percent):
    result = connection.execute(
        text("""
            INSERT INTO promotions (product_id, discount_percent)
            VALUES (:product_id, :discount_percent)
        """),
        {"product_id": product_id, "discount_percent": discount_percent},
    )
    return result.lastrowid


def update_promotion(connection, promotion_id, promotion):
    connection.execute(
        text("""
            UPDATE promotions
            SET discount_percent = :discount_percent, is_active = :is_active
            WHERE id = :id
        """),
        {"id": promotion_id, "discount_percent": promotion["discount_percent"],
         "is_active": promotion["is_active"]},
    )
