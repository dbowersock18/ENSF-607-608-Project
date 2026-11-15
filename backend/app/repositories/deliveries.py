# Delivery database queries
from datetime import timezone
from sqlalchemy import text


def insert_pickup(connection, order_id, store_id):
    result = connection.execute(
        text("""
            INSERT INTO deliveries (
                order_id, pickup_store_name, pickup_address
            )
            SELECT
                :order_id,
                s.name,
                CONCAT_WS(
                    ', ',
                    a.street,
                    a.city,
                    CONCAT_WS(' ', a.province, NULLIF(a.postal_code, '')),
                    a.country
                )
            FROM stores s
            JOIN addresses a ON a.id = s.address_id
            WHERE s.id = :store_id
        """),
        {"order_id": order_id, "store_id": store_id},
    )
    return result.rowcount == 1


def get_pickup(connection, order_id):
    row = connection.execute(
        text("""
            SELECT id, order_id, method, pickup_store_name, pickup_address, picked_up_at
            FROM deliveries
            WHERE order_id = :order_id
        """),
        {"order_id": order_id},
    ).mappings().first()

    if row is None:
        return None

    pickup = dict(row)
    if pickup["picked_up_at"] is not None:
        pickup["picked_up_at"] = pickup["picked_up_at"].replace(tzinfo=timezone.utc)

    return pickup


def mark_picked_up(connection, order_id):
    connection.execute(
        text("""
            UPDATE deliveries
            SET picked_up_at = UTC_TIMESTAMP(6)
            WHERE order_id = :order_id
              AND picked_up_at IS NULL
        """),
        {"order_id": order_id},
    )
