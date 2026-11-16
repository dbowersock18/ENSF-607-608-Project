
from sqlalchemy import text


def get_marketplace_activity(connection, user_id: int, role: str) -> dict:
    """
    Retrieve marketplace activity based on the authenticated user's role.

    Admin:
        Returns statistics for the entire marketplace.

    Seller:
        Returns statistics for stores owned by the seller.

    Buyer:
        Returns statistics for the buyer's own purchases.

    Args:
        connection: Active SQLAlchemy database connection.
        user_id: ID of the authenticated user.
        role: User role (admin, seller, or buyer).

    Returns:
        Dictionary containing the activity statistics for the user.
    """

    # ---------------------------------------------------------
    # ADMIN REPORT
    # Administrators can view statistics across the marketplace.
    # ---------------------------------------------------------
    if role == "admin":
        result = connection.execute(
            text("""
                SELECT
                    -- Total number of listings, including inactive ones.
                    (SELECT COUNT(*)
                     FROM listings) AS total_listings,

                    -- Listings that are active and belong to active stores.
                    (SELECT COUNT(*)
                     FROM listings l
                     JOIN stores s ON s.id = l.store_id
                     WHERE l.is_active = TRUE
                       AND s.is_active = TRUE) AS active_listings,

                    -- Total number of orders, regardless of status.
                    (SELECT COUNT(*)
                     FROM orders) AS total_orders,

                    -- Orders successfully completed by sellers.
                    (SELECT COUNT(*)
                     FROM orders
                     WHERE status = 'completed') AS completed_orders,

                    -- Orders that were cancelled.
                    (SELECT COUNT(*)
                     FROM orders
                     WHERE status = 'cancelled') AS cancelled_orders,

                    -- Total value of completed orders.
                    -- This is order value, not verified payment revenue.
                    (SELECT COALESCE(SUM(total_amount), 0)
                     FROM orders
                     WHERE status = 'completed') AS completed_order_value,

                    -- Total quantity of products in completed orders.
                    -- Quantities retain their recorded units (kg, units, etc.).
                    (SELECT COALESCE(SUM(oi.quantity), 0)
                     FROM order_items oi
                     JOIN orders o ON o.id = oi.order_id
                     WHERE o.status = 'completed') AS quantity_sold,

                    -- Total number of registered seller accounts.
                    (SELECT COUNT(*)
                     FROM users
                     WHERE role = 'seller') AS total_sellers,

                    -- Total number of registered buyer accounts.
                    (SELECT COUNT(*)
                     FROM users
                     WHERE role = 'buyer') AS total_buyers
            """)
        ).mappings().one()

    # ---------------------------------------------------------
    # SELLER REPORT
    # Sellers can only see activity from their own stores.
    # The seller's user ID is used to restrict every query.
    # ---------------------------------------------------------
    elif role == "seller":
        result = connection.execute(
            text("""
                SELECT
                    -- Total listings belonging to the seller's stores.
                    (SELECT COUNT(*)
                     FROM listings l
                     JOIN stores s ON s.id = l.store_id
                     WHERE s.seller_user_id = :user_id)
                        AS total_listings,

                    -- Active listings belonging to active stores.
                    (SELECT COUNT(*)
                     FROM listings l
                     JOIN stores s ON s.id = l.store_id
                     WHERE s.seller_user_id = :user_id
                       AND l.is_active = TRUE
                       AND s.is_active = TRUE)
                        AS active_listings,

                    -- Total orders received by the seller's stores.
                    (SELECT COUNT(*)
                     FROM orders o
                     JOIN stores s ON s.id = o.store_id
                     WHERE s.seller_user_id = :user_id)
                        AS total_orders,

                    -- Completed orders received by the seller.
                    (SELECT COUNT(*)
                     FROM orders o
                     JOIN stores s ON s.id = o.store_id
                     WHERE s.seller_user_id = :user_id
                       AND o.status = 'completed')
                        AS completed_orders,

                    -- Cancelled orders received by the seller.
                    (SELECT COUNT(*)
                     FROM orders o
                     JOIN stores s ON s.id = o.store_id
                     WHERE s.seller_user_id = :user_id
                       AND o.status = 'cancelled')
                        AS cancelled_orders,

                    -- Total value of the seller's completed orders.
                    (SELECT COALESCE(SUM(o.total_amount), 0)
                     FROM orders o
                     JOIN stores s ON s.id = o.store_id
                     WHERE s.seller_user_id = :user_id
                       AND o.status = 'completed')
                        AS completed_order_value,

                    -- Total product quantity sold by the seller.
                    (SELECT COALESCE(SUM(oi.quantity), 0)
                     FROM order_items oi
                     JOIN orders o ON o.id = oi.order_id
                     JOIN stores s ON s.id = o.store_id
                     WHERE s.seller_user_id = :user_id
                       AND o.status = 'completed')
                        AS quantity_sold
            """),
            # Bind the authenticated seller's ID to the SQL queries.
            {"user_id": user_id},
        ).mappings().one()

    # ---------------------------------------------------------
    # BUYER REPORT
    # Buyers can only see statistics from their own orders.
    # ---------------------------------------------------------
    elif role == "buyer":
        result = connection.execute(
            text("""
                SELECT
                    -- Total orders placed by this buyer.
                    (SELECT COUNT(*)
                     FROM orders
                     WHERE buyer_user_id = :user_id)
                        AS total_orders,

                    -- Number of orders successfully completed.
                    (SELECT COUNT(*)
                     FROM orders
                     WHERE buyer_user_id = :user_id
                       AND status = 'completed')
                        AS completed_orders,

                    -- Total value of the buyer's completed orders.
                    -- This does not confirm that payment was received.
                    (SELECT COALESCE(SUM(total_amount), 0)
                     FROM orders
                     WHERE buyer_user_id = :user_id
                       AND status = 'completed')
                        AS total_spent,

                    -- Total product quantity purchased through completed orders.
                    (SELECT COALESCE(SUM(oi.quantity), 0)
                     FROM order_items oi
                     JOIN orders o ON o.id = oi.order_id
                     WHERE o.buyer_user_id = :user_id
                       AND o.status = 'completed')
                        AS quantity_purchased,

                    -- Count distinct sellers whose stores fulfilled completed orders.
                    (SELECT COUNT(DISTINCT s.seller_user_id)
                     FROM orders o
                     JOIN stores s ON s.id = o.store_id
                     WHERE o.buyer_user_id = :user_id
                       AND o.status = 'completed')
                        AS sellers_supported
            """),
            # Bind the authenticated buyer's ID to the SQL queries.
            {"user_id": user_id},
        ).mappings().one()

    else:
        # Reject unsupported roles instead of returning unrestricted data.
        raise ValueError("Unsupported user role")

    # Convert SQLAlchemy's mapping result into a regular Python dictionary.
    return dict(result)
