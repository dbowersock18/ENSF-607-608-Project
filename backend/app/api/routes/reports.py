
from fastapi import APIRouter, Depends, HTTPException

# Authentication dependency that allows marketplace users
# (administrators, sellers and buyers) to access the route.
from app.core.security import get_current_market_user

# Service containing the marketplace activity reporting logic.
from app.services import reports as reports_service

# Response schemas for the three user roles.
from app.schemas.reports import (
    AdminMarketplaceActivity,
    SellerMarketplaceActivity,
    BuyerMarketplaceActivity,
    FoodRecoveryItem,
    InventoryUtilizationItem,
    RegionalImpactItem,
)


# Create the reports API router.
router = APIRouter(
    prefix="/api/reports",
    tags=["Reports"],
)


@router.get(
    "/marketplace-activity",
    response_model=(
        AdminMarketplaceActivity
        | SellerMarketplaceActivity
        | BuyerMarketplaceActivity
    ),
)
def get_marketplace_activity(
    # Obtain the authenticated user's ID and role.
    # The user cannot choose another user's identity through this endpoint.
    user: dict = Depends(get_current_market_user),
):
    """
    Return marketplace activity based on the authenticated user's role.

    Admin:
        Marketplace-wide statistics.

    Seller:
        Statistics for the seller's own stores.

    Buyer:
        Personal purchasing statistics.
    """

    try:
        # Delegate report generation to the service layer.
        return reports_service.get_marketplace_activity_report(user)

    except ValueError as error:
        # Return HTTP 403 if the user's role is not supported.
        raise HTTPException(
            status_code=403,
            detail=str(error),
        ) from error


@router.get(
    "/food-recovery",
    response_model=list[FoodRecoveryItem],
)
def get_food_recovery(
    user: dict = Depends(get_current_market_user),
):
    """
    Return completed product sales based on the user's role.

    Admin: Marketplace-wide results.
    Seller: Results from the seller's own stores.
    Buyer: The buyer's own completed purchases.
    """

    try:
        return reports_service.get_food_recovery_report(user)

    except ValueError as error:
        raise HTTPException(
            status_code=403,
            detail=str(error),
        ) from error


@router.get(
    "/inventory-utilization",
    response_model=list[InventoryUtilizationItem],
)
def get_inventory_utilization(
    user: dict = Depends(get_current_market_user),
):
    """
    Return available and reserved inventory based on the user's role.

    Admin: Marketplace-wide inventory.
    Seller: Inventory from the seller's own stores.
    Buyer: no inventory data (an empty list).
    """

    try:
        return reports_service.get_inventory_utilization_report(user)

    except ValueError as error:
        raise HTTPException(
            status_code=403,
            detail=str(error),
        ) from error

@router.get(
    "/regional-impact",
    response_model=list[RegionalImpactItem],
)
def get_regional_impact(
    user: dict = Depends(get_current_market_user),
):
    """
    Return regional marketplace impact based on the user's role.

    Admin: All completed marketplace orders.
    Seller: Completed orders from the seller's own stores.
    Buyer: The buyer's own completed orders.
    """

    try:
        return reports_service.get_regional_impact_report(user)

    except ValueError as error:
        raise HTTPException(
            status_code=403,
            detail=str(error),
        ) from error