# inventory.py
# inventory database queries
from sqlalchemy import text

def insert_inventory(connection, product_id, quantity):
    connection.execute(
        text("""
            INSERT INTO inventory (
                product_id,
                quantity_available,
                quantity_reserved
            )
            VALUES (:product_id, :quantity, 0)
        """),
        {
            "product_id": product_id,
            "quantity": quantity,
        },
    )

def get_inventory_for_update(connection, product_id):
    row = connection.execute(
        text("""
            SELECT product_id, quantity_available, quantity_reserved
            FROM inventory
            WHERE product_id = :product_id
            FOR UPDATE
        """),
        {"product_id": product_id},
    ).mappings().first()
    # FOR UPDATE locks the selected row for the duration of the transaction, 
    # preventing other transactions from modifying it until the current transaction is complete. 
    return dict(row) if row else None

def reserve_stock(connection, product_id, quantity):
    result = connection.execute(
        text("""
            UPDATE inventory
            SET quantity_available = quantity_available - :quantity,
                quantity_reserved = quantity_reserved + :quantity
            WHERE product_id = :product_id
              AND quantity_available >= :quantity
        """),
        {
            "product_id": product_id,
            "quantity": quantity,
        },
    )

    return result.rowcount == 1
    # Returns True if the stock was successfully reserved, False otherwise


def release_reserved_stock(connection, product_id, quantity):
    # Move reserved quantity back to available inventory.
    result = connection.execute(
        text("""
            UPDATE inventory
            SET quantity_reserved = quantity_reserved - :quantity,
                quantity_available = quantity_available + :quantity
            WHERE product_id = :product_id
              AND quantity_reserved >= :quantity
        """),
        {
            "product_id": product_id,
            "quantity": quantity,
        },
    )

    return result.rowcount == 1
    # Returns True if the reserved stock was successfully released, False otherwise


def remove_reserved_stock(connection, product_id, quantity):
    # Order completed: the reserved quantity has been picked up, so it leaves the inventory.
    result = connection.execute(
        text("""
            UPDATE inventory
            SET quantity_reserved = quantity_reserved - :quantity
            WHERE product_id = :product_id
              AND quantity_reserved >= :quantity
        """),
        {"product_id": product_id, "quantity": quantity},
    )

    return result.rowcount == 1
    # Returns True if the reserved stock was removed, False if not enough was reserved
