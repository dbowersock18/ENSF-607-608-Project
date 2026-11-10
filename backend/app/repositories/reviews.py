# Review database queries
from sqlalchemy import text


REVIEW_COLUMNS = "id, buyer_user_id, store_id, rating, comment, created_at, updated_at"


def list_reviews(connection, store_id):
    rows = connection.execute(
        text(f"SELECT {REVIEW_COLUMNS} FROM reviews WHERE store_id = :store_id ORDER BY id DESC"),
        {"store_id": store_id},
    ).mappings().all()
    return [dict(row) for row in rows]


def get_review(connection, review_id, lock=False):
    sql = f"SELECT {REVIEW_COLUMNS} FROM reviews WHERE id = :id"
    if lock:
        sql += " FOR UPDATE"
    row = connection.execute(text(sql), {"id": review_id}).mappings().first()
    return dict(row) if row else None


def buyer_exists(connection, user_id):
    return connection.execute(
        text("SELECT user_id FROM buyers WHERE user_id = :id"), {"id": user_id}
    ).first() is not None


def insert_review(connection, user_id, data):
    result = connection.execute(
        text("""
            INSERT INTO reviews (buyer_user_id, store_id, rating, comment)
            VALUES (:buyer_user_id, :store_id, :rating, :comment)
        """),
        {"buyer_user_id": user_id, **data},
    )
    return result.lastrowid


def update_review(connection, review_id, review):
    connection.execute(
        text("UPDATE reviews SET rating = :rating, comment = :comment WHERE id = :id"),
        {"id": review_id, "rating": review["rating"], "comment": review["comment"]},
    )


def delete_review(connection, review_id):
    connection.execute(text("DELETE FROM reviews WHERE id = :id"), {"id": review_id})
