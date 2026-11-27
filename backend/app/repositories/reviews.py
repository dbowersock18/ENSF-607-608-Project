# Review database queries
# Each review belongs to one order; the buyer and the store come from that order.
from sqlalchemy import text


REVIEW_COLUMNS = """
    r.id, r.order_id, o.buyer_user_id, o.store_id, r.rating, r.comment,
    r.created_at, r.updated_at
"""
REVIEW_FROM = " FROM reviews r JOIN orders o ON o.id = r.order_id"


def list_reviews(connection, store_id):
    # A store's reviews: the reviews of its orders, newest first.
    rows = connection.execute(
        text(f"SELECT {REVIEW_COLUMNS}{REVIEW_FROM} WHERE o.store_id = :store_id ORDER BY r.id DESC"),
        {"store_id": store_id},
    ).mappings().all()
    return [dict(row) for row in rows]


def list_buyer_reviews(connection, buyer_user_id):
    rows = connection.execute(
        text(f"SELECT {REVIEW_COLUMNS}{REVIEW_FROM} WHERE o.buyer_user_id = :buyer ORDER BY r.id DESC"),
        {"buyer": buyer_user_id},
    ).mappings().all()
    return [dict(row) for row in rows]


def get_review(connection, review_id, lock=False):
    sql = f"SELECT {REVIEW_COLUMNS}{REVIEW_FROM} WHERE r.id = :id"
    if lock:
        sql += " FOR UPDATE OF r"
    row = connection.execute(text(sql), {"id": review_id}).mappings().first()
    return dict(row) if row else None


def insert_review(connection, order_id, rating, comment):
    result = connection.execute(
        text("INSERT INTO reviews (order_id, rating, comment) VALUES (:order_id, :rating, :comment)"),
        {"order_id": order_id, "rating": rating, "comment": comment},
    )
    return result.lastrowid


def update_review(connection, review_id, review):
    connection.execute(
        text("UPDATE reviews SET rating = :rating, comment = :comment WHERE id = :id"),
        {"id": review_id, "rating": review["rating"], "comment": review["comment"]},
    )


def delete_review(connection, review_id):
    connection.execute(text("DELETE FROM reviews WHERE id = :id"), {"id": review_id})
