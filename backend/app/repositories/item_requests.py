# Item request database queries
from sqlalchemy import text


REQUEST_COLUMNS = """
    id, buyer_user_id, item_name, description, quantity, unit,
    max_unit_price, status, created_at, updated_at
"""


def list_open_requests(connection):
    rows = connection.execute(text(f"""
        SELECT {REQUEST_COLUMNS} FROM item_requests
        WHERE status = 'open'
        ORDER BY id DESC
    """)).mappings().all()
    return [dict(row) for row in rows]


def list_my_requests(connection, user_id):
    rows = connection.execute(
        text(f"""
            SELECT {REQUEST_COLUMNS} FROM item_requests
            WHERE buyer_user_id = :user_id
            ORDER BY id DESC
        """),
        {"user_id": user_id},
    ).mappings().all()
    return [dict(row) for row in rows]


def get_request(connection, request_id, lock=False):
    sql = f"SELECT {REQUEST_COLUMNS} FROM item_requests WHERE id = :id"
    if lock:
        sql += " FOR UPDATE"
    row = connection.execute(text(sql), {"id": request_id}).mappings().first()
    return dict(row) if row else None


def buyer_exists(connection, user_id):
    return connection.execute(
        text("SELECT user_id FROM buyers WHERE user_id = :id"), {"id": user_id}
    ).first() is not None


def insert_request(connection, user_id, data):
    result = connection.execute(
        text("""
            INSERT INTO item_requests
                (buyer_user_id, item_name, description, quantity, unit, max_unit_price)
            VALUES (:buyer_user_id, :item_name, :description, :quantity, :unit, :max_unit_price)
        """),
        {"buyer_user_id": user_id, **data},
    )
    return result.lastrowid


def update_request(connection, request_id, item_request):
    connection.execute(
        text("""
            UPDATE item_requests
            SET item_name = :item_name, description = :description,
                quantity = :quantity, unit = :unit,
                max_unit_price = :max_unit_price, status = :status
            WHERE id = :id
        """),
        {"id": request_id, "item_name": item_request["item_name"],
         "description": item_request["description"], "quantity": item_request["quantity"],
         "unit": item_request["unit"], "max_unit_price": item_request["max_unit_price"],
         "status": item_request["status"]},
    )


def find_matches_for_listing(connection, listing_id):
    # Open requests that a product in this listing may satisfy: the names overlap
    # (either contains the other, case-insensitive) and the price is within the
    # buyer's maximum, if they set one.
    rows = connection.execute(
        text("""
            SELECT r.id AS request_id, r.buyer_user_id, r.item_name,
                   p.id AS product_id, p.name AS product_name, p.price
            FROM item_requests r
            JOIN products p ON p.listing_id = :listing_id AND p.is_active = TRUE
            WHERE r.status = 'open'
              AND (p.name LIKE CONCAT('%', r.item_name, '%')
                   OR r.item_name LIKE CONCAT('%', p.name, '%'))
              AND (r.max_unit_price IS NULL OR p.price <= r.max_unit_price)
            ORDER BY r.id, p.id
        """),
        {"listing_id": listing_id},
    ).mappings().all()
    return [dict(row) for row in rows]


def list_all_requests(connection):
    rows = connection.execute(
        text(f"""
            SELECT {REQUEST_COLUMNS}
            FROM item_requests
            ORDER BY id DESC
        """)).mappings().all()

    return [dict(row) for row in rows]

