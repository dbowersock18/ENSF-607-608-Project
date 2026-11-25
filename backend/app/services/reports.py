
# Database engine used by the application.
from app.core.db import engine

# Repository containing the marketplace reporting queries.
from app.repositories import reports as reports_repo


def get_marketplace_activity_report(user: dict) -> dict:
    """
    Retrieve marketplace activity for the authenticated user.

    The report returned depends on the user's role:

    - Admin: marketplace-wide statistics.
    - Seller: statistics for the seller's own stores.
    - Buyer: statistics for the buyer's own purchases.

    Args:
        user: Authenticated user information containing
              the user's ID and role.

    Returns:
        Dictionary containing the appropriate activity report.
    """

    # Extract the authenticated user's ID and role.
    # These values come from the authentication dependency,
    # not from user-supplied request parameters.
    user_id = user["id"]
    role = user["role"]

    # Open a read-only database connection to retrieve the report.
    with engine.connect() as connection:

        # Delegate the SQL queries and role-specific data filtering
        # to the reports repository.
        report = reports_repo.get_marketplace_activity(
            connection=connection,
            user_id=user_id,
            role=role,
        )

    # Return the report to the API route.
    return report

def get_food_recovery_report(user: dict) -> list[dict]:
    """
    Retrieve Food Recovery data for the authenticated user.
    """

    user_id = user["id"]
    role = user["role"]

    with engine.connect() as connection:
        report = reports_repo.get_food_recovery(
            connection=connection,
            user_id=user_id,
            role=role,
        )

    return report

def get_inventory_utilization_report(user: dict) -> list[dict]:
    """
    Retrieve available and reserved inventory for the authenticated user.
    """

    user_id = user["id"]
    role = user["role"]

    with engine.connect() as connection:
        report = reports_repo.get_inventory_utilization(
            connection=connection,
            user_id=user_id,
            role=role,
        )

    return report

def get_regional_impact_report(user: dict) -> list[dict]:
    """
    Retrieve regional marketplace impact for the authenticated user.
    """

    user_id = user["id"]
    role = user["role"]

    with engine.connect() as connection:
        report = reports_repo.get_regional_impact(
            connection=connection,
            user_id=user_id,
            role=role,
        )

    return report