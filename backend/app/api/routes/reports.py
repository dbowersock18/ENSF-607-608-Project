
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
