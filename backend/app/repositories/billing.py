from sqlalchemy import text


def insert_receipt(connection, order_id, total_amount):
    connection.execute(
        text("""
            INSERT INTO billing (order_id, total_amount)
            VALUES (:order_id, :total_amount)
        """),
        {"order_id": order_id, "total_amount": total_amount},
    )


def get_receipt(connection, order_id):
    row = connection.execute(
        text("""
            SELECT order_id, total_amount, issued_at
            FROM billing
            WHERE order_id = :order_id
        """),
        {"order_id": order_id},
    ).mappings().first()
    return dict(row) if row else None
