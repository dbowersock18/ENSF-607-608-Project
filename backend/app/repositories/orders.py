# Order queries
from sqlalchemy import text

ORDER_COLUMNS = """
    id, listing_id, buyer_name, quantity, status, status_reason, created_at, updated_at
"""


def insert_order(connection, listing_id, buyer_name, quantity) -> int:
    sql = text("""
        INSERT INTO orders (listing_id, buyer_name, quantity, status)
        VALUES (:listing_id, :buyer_name, :quantity, 'placed')
    """)
    result = connection.execute(
        sql, {"listing_id": listing_id, "buyer_name": buyer_name, "quantity": quantity}
    )
    return result.lastrowid


def get_order(connection, order_id, lock=False):
    # lock=True keeps other transactions from changing the order until this one commits.
    sql = f"SELECT {ORDER_COLUMNS} FROM orders WHERE id = :id"
    if lock:
        sql += " FOR UPDATE"
    row = connection.execute(text(sql), {"id": order_id}).mappings().first()
    return dict(row) if row else None


def list_orders(connection, limit=50):
    sql = text(f"""
        SELECT {ORDER_COLUMNS}
        FROM orders
        ORDER BY id DESC
        LIMIT :limit
    """)
    return [dict(row) for row in connection.execute(sql, {"limit": limit}).mappings()]


def update_status(connection, order_id, status, reason=None):
    sql = text("""
        UPDATE orders
        SET status = :status, status_reason = :reason
        WHERE id = :id
    """)
    connection.execute(sql, {"id": order_id, "status": status, "reason": reason})
