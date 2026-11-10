# Store database queries
from sqlalchemy import text


STORE_SELECT = """
    SELECT s.id, s.seller_user_id, s.name, s.description, s.is_active,
           s.created_at, a.street, a.city, a.province, a.postal_code, a.country
    FROM stores s
    JOIN addresses a ON a.id = s.address_id
"""


def store_from_row(row):
    if row is None:
        return None
    return {
        "id": row["id"],
        "seller_user_id": row["seller_user_id"],
        "name": row["name"],
        "description": row["description"],
        "is_active": row["is_active"],
        "created_at": row["created_at"],
        "address": {
            "street": row["street"],
            "city": row["city"],
            "province": row["province"],
            "postal_code": row["postal_code"],
            "country": row["country"],
        },
    }


def list_stores(connection, seller_user_id=None, include_inactive=False):
    conditions = []
    parameters = {}
    if not include_inactive:
        conditions.append("s.is_active = TRUE")
    if seller_user_id is not None:
        conditions.append("s.seller_user_id = :seller_user_id")
        parameters["seller_user_id"] = seller_user_id
    where = " WHERE " + " AND ".join(conditions) if conditions else ""
    rows = connection.execute(
        text(STORE_SELECT + where + " ORDER BY s.id DESC"), parameters
    ).mappings().all()
    return [store_from_row(row) for row in rows]


def get_store(connection, store_id):
    row = connection.execute(
        text(STORE_SELECT + " WHERE s.id = :id"), {"id": store_id}
    ).mappings().first()
    return store_from_row(row)


def get_store_for_update(connection, store_id):
    # Lock this row until the transaction finishes so edits cannot overlap.
    row = connection.execute(
        text("""
            SELECT seller_user_id, address_id, name, description, is_active
            FROM stores WHERE id = :id FOR UPDATE
        """),
        {"id": store_id},
    ).mappings().first()
    return dict(row) if row else None


def seller_exists(connection, user_id):
    return connection.execute(
        text("SELECT user_id FROM sellers WHERE user_id = :id"), {"id": user_id}
    ).first() is not None


def insert_address(connection, user_id, address):
    result = connection.execute(
        text("""
            INSERT INTO addresses
                (owner_user_id, street, city, province, postal_code, country)
            VALUES (:owner_user_id, :street, :city, :province, :postal_code, :country)
        """),
        {"owner_user_id": user_id, **address},
    )
    return result.lastrowid


def update_address(connection, address_id, user_id, address):
    connection.execute(
        text("""
            UPDATE addresses
            SET street = :street, city = :city, province = :province,
                postal_code = :postal_code, country = :country
            WHERE id = :id AND owner_user_id = :owner_user_id
        """),
        {"id": address_id, "owner_user_id": user_id, **address},
    )


def insert_store(connection, user_id, name, description, address_id):
    result = connection.execute(
        text("""
            INSERT INTO stores (seller_user_id, name, description, address_id)
            VALUES (:seller_user_id, :name, :description, :address_id)
        """),
        {"seller_user_id": user_id, "name": name,
         "description": description, "address_id": address_id},
    )
    return result.lastrowid


def update_store(connection, store_id, store):
    connection.execute(
        text("""
            UPDATE stores
            SET name = :name, description = :description, is_active = :is_active
            WHERE id = :id
        """),
        {"id": store_id, "name": store["name"],
         "description": store["description"], "is_active": store["is_active"]},
    )


def list_active_seller_ids(connection):
    # User ids of every seller whose account is active.
    rows = connection.execute(text("""
        SELECT s.user_id
        FROM sellers s
        JOIN users u ON u.id = s.user_id
        WHERE u.is_active = TRUE
        ORDER BY s.user_id
    """))
    return [row.user_id for row in rows]
