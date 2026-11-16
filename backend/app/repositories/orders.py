# Order queries
from sqlalchemy import bindparam, text

# reservation_expired is TRUE once the reservation deadline has passed, using the
# database clock, so the expiry check happens in the same query that locks the order.
ORDER_COLUMNS = """
    id, buyer_user_id, store_id, buyer_name, total_amount, status, status_reason,
    stock_reserved, reserved_at, reservation_expires_at,
    (reservation_expires_at IS NOT NULL
     AND reservation_expires_at <= CURRENT_TIMESTAMP) AS reservation_expired,
    created_at, updated_at
"""


def insert_order(connection, buyer_user_id, store_id, buyer_name, total_amount) -> int:
    sql = text("""
        INSERT INTO orders (buyer_user_id, store_id, buyer_name, total_amount, status)
        VALUES (:buyer_user_id, :store_id, :buyer_name, :total_amount, 'placed')
    """)
    result = connection.execute(
        sql, {"buyer_user_id": buyer_user_id, "store_id": store_id, "buyer_name": buyer_name, "total_amount": total_amount}
    )
    return result.lastrowid


def get_order(connection, order_id, lock=False):
    # lock=True keeps other transactions from changing the order until this one commits.
    sql = f"SELECT {ORDER_COLUMNS} FROM orders WHERE id = :id"
    if lock:
        sql += " FOR UPDATE"
    row = connection.execute(text(sql), {"id": order_id}).mappings().first()
    return dict(row) if row else None


def list_orders(connection, user_id, role, limit=200):
    sql = f"SELECT {ORDER_COLUMNS} FROM orders"

    if role == "buyer":
        sql += " WHERE buyer_user_id = :user_id"
    elif role == "seller":
        sql += """
            WHERE store_id IN (
                SELECT id
                FROM stores
                WHERE seller_user_id = :user_id
            )
        """
    elif role != "admin":
        raise ValueError("Unsupported order role")

    sql += " ORDER BY id DESC LIMIT :limit"
    rows = connection.execute(text(sql), {"user_id": user_id, "limit": limit}).mappings().all()
    return [dict(row) for row in rows]


def list_all_orders(connection, order_id=None, status=None, store_id=None, buyer_user_id=None,
                    limit=100, offset=0):
    # Every order, for admins, newest first, with the store's name and seller.
    # All filters are optional.
    conditions = []
    params = {"limit": limit, "offset": offset}
    for column, value in (("id", order_id), ("status", status),
                          ("store_id", store_id), ("buyer_user_id", buyer_user_id)):
        if value is not None:
            conditions.append(f"{column} = :{column}")
            params[column] = value
    where = f"WHERE {' AND '.join(conditions)}" if conditions else ""

    # The orders are selected first, so their columns do not clash with the stores
    # table's own id and created_at.
    rows = connection.execute(
        text(f"""
            SELECT o.*, s.name AS store_name, s.seller_user_id
            FROM (SELECT {ORDER_COLUMNS} FROM orders {where}) AS o
            JOIN stores s ON s.id = o.store_id
            ORDER BY o.id DESC
            LIMIT :limit OFFSET :offset
        """),
        params,
    ).mappings().all()
    return [dict(row) for row in rows]


def update_status(connection, order_id, status, reason=None):
    sql = text("""
        UPDATE orders
        SET status = :status, status_reason = :reason
        WHERE id = :id
    """)
    connection.execute(sql, {"id": order_id, "status": status, "reason": reason})


def set_stock_reserved(connection, order_id, stock_reserved):
    # TRUE while the order holds reserved stock in the inventory table.
    connection.execute(
        text("UPDATE orders SET stock_reserved = :stock_reserved WHERE id = :id"),
        {"id": order_id, "stock_reserved": stock_reserved},
    )


def buyer_exists(connection, user_id):
    row = connection.execute(text("SELECT user_id FROM buyers WHERE user_id = :user_id"), {"user_id": user_id}).first()

    return row is not None


def insert_item(connection, order_id, product_id, product_name, quantity, unit_price, unit):
    connection.execute(
        text("""
            INSERT INTO order_items (
                order_id, product_id, product_name,
                quantity, unit_price, unit
            )
            VALUES (
                :order_id, :product_id, :product_name,
                :quantity, :unit_price, :unit
            )
        """),
        {
            "order_id": order_id,
            "product_id": product_id,
            "product_name": product_name,
            "quantity": quantity,
            "unit_price": unit_price,
            "unit": unit,
        },
    )


# Get all items for an order from order_items, including line totals.
# Avoid using the products table, since product details may change after the order is placed.
def get_items(connection, order_id):
    rows = connection.execute(
        text("""
            SELECT product_id, product_name, quantity, unit_price, unit,
                   ROUND(quantity * unit_price, 2) AS line_total
            FROM order_items
            WHERE order_id = :order_id
            ORDER BY product_id
        """),
        {"order_id": order_id},
    ).mappings().all()

    return [dict(row) for row in rows]

def get_items_for_orders(connection, order_ids):
    # Items for many orders in one query, instead of one query per order.
    # Returns {order_id: [items]}; every requested order has an entry.
    items = {order_id: [] for order_id in order_ids}
    if not order_ids:
        return items
    rows = connection.execute(
        text("""
            SELECT order_id, product_id, product_name, quantity, unit_price, unit,
                   ROUND(quantity * unit_price, 2) AS line_total
            FROM order_items
            WHERE order_id IN :order_ids
            ORDER BY order_id, product_id
        """).bindparams(bindparam("order_ids", expanding=True)),
        {"order_ids": list(order_ids)},
    ).mappings().all()
    for row in rows:
        item = dict(row)
        items[item.pop("order_id")].append(item)
    return items

#function to set the reservation expiry time for an order
def set_reservation_expiry(connection, order_id):
    connection.execute(
        text("""
            UPDATE orders
            SET reserved_at = CURRENT_TIMESTAMP,
                reservation_expires_at = DATE_ADD(CURRENT_TIMESTAMP, INTERVAL 1 HOUR)
            WHERE id = :id
        """),
        {"id": order_id},
    )

#function to find expired reservations
def get_expired_reservations(connection):
    # Reserved orders whose deadline has passed, oldest deadline first.
    rows = connection.execute(
        text("""
            SELECT id
            FROM orders
            WHERE status = 'reserved'
              AND stock_reserved = TRUE
              AND reservation_expires_at <= CURRENT_TIMESTAMP
            ORDER BY reservation_expires_at
        """)
    ).mappings().all()

    return [dict(row) for row in rows]