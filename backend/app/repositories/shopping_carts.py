from sqlalchemy import bindparam, text


def list_items(connection, buyer_id):
    rows = connection.execute(
        text("""
            SELECT product_id, quantity
            FROM shopping_cart_items
            WHERE buyer_user_id = :buyer_id
            ORDER BY product_id
        """),
        {"buyer_id": buyer_id},
    ).mappings().all()
    return [dict(row) for row in rows]


def lock_buyer(connection, buyer_id):
    # Lock the buyer even when their cart is empty.
    return connection.execute(
        text("SELECT user_id FROM buyers WHERE user_id = :buyer_id FOR UPDATE"),
        {"buyer_id": buyer_id},
    ).first() is not None


def existing_product_ids(connection, product_ids):
    query = text("SELECT id FROM products WHERE id IN :ids").bindparams(
        bindparam("ids", expanding=True)
    )
    return set(connection.execute(query, {"ids": product_ids}).scalars())


def replace_items(connection, buyer_id, items):
    connection.execute(
        text("DELETE FROM shopping_cart_items WHERE buyer_user_id = :buyer_id"),
        {"buyer_id": buyer_id},
    )
    if items:
        connection.execute(
            text("""
                INSERT INTO shopping_cart_items (buyer_user_id, product_id, quantity)
                VALUES (:buyer_id, :product_id, :quantity)
            """),
            [{"buyer_id": buyer_id, **item} for item in items],
        )

def ensure_cart(connection, buyer_id):
    connection.execute(
        text("""
            INSERT INTO shopping_carts (buyer_user_id)
            VALUES (:buyer_id)
            ON DUPLICATE KEY UPDATE buyer_user_id = :buyer_id
        """),
        {"buyer_id": buyer_id},
    )

def remove_ordered_items(connection, buyer_id, items):
    for item in items:
        parameters = {
            "buyer_id": buyer_id,
            "product_id": item.product_id,
            "quantity": item.quantity,
        }
        connection.execute(
            text("""
                DELETE FROM shopping_cart_items
                WHERE buyer_user_id = :buyer_id AND product_id = :product_id
                  AND quantity <= :quantity
            """),
            parameters,
        )
        connection.execute(
            text("""
                UPDATE shopping_cart_items SET quantity = quantity - :quantity
                WHERE buyer_user_id = :buyer_id AND product_id = :product_id
            """),
            parameters,
        )
