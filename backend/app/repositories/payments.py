# Payment queries (one payment per order; see the payments table in schema.sql)
from sqlalchemy import text

PAYMENT_COLUMNS = """
    order_id, method, status, card_brand, card_last4, gateway_token, failure_reason,
    created_at, updated_at
"""


def insert_payment(connection, order_id, method, status, card_brand=None, card_last4=None,
                   gateway_token=None):
    connection.execute(
        text("""
            INSERT INTO payments (order_id, method, status, card_brand, card_last4, gateway_token)
            VALUES (:order_id, :method, :status, :card_brand, :card_last4, :gateway_token)
        """),
        {
            "order_id": order_id,
            "method": method,
            "status": status,
            "card_brand": card_brand,
            "card_last4": card_last4,
            "gateway_token": gateway_token,
        },
    )


def get_payment(connection, order_id, lock=False):
    sql = f"SELECT {PAYMENT_COLUMNS} FROM payments WHERE order_id = :order_id"
    if lock:
        sql += " FOR UPDATE"
    row = connection.execute(text(sql), {"order_id": order_id}).mappings().first()
    return dict(row) if row else None


def update_status(connection, order_id, status, failure_reason=None):
    connection.execute(
        text("""
            UPDATE payments
            SET status = :status, failure_reason = :failure_reason
            WHERE order_id = :order_id
        """),
        {"order_id": order_id, "status": status, "failure_reason": failure_reason},
    )
