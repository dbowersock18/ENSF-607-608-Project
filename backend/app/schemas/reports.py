
from decimal import Decimal
from datetime import date
from pydantic import BaseModel


# ---------------------------------------------------------
# ADMIN REPORT SCHEMA
# Defines marketplace-wide activity statistics.
# ---------------------------------------------------------
class AdminMarketplaceActivity(BaseModel):
    # Listing statistics
    total_listings: int
    active_listings: int

    # Order statistics
    total_orders: int
    completed_orders: int
    cancelled_orders: int

    # Completed order value and product quantities
    completed_order_value: Decimal
    quantity_sold: Decimal

    # Marketplace user statistics
    total_sellers: int
    total_buyers: int


# ---------------------------------------------------------
# SELLER REPORT SCHEMA
# Defines activity statistics for the seller's own stores.
# ---------------------------------------------------------
class SellerMarketplaceActivity(BaseModel):
    # Listing statistics
    total_listings: int
    active_listings: int

    # Order statistics
    total_orders: int
    completed_orders: int
    cancelled_orders: int

    # Completed order value and product quantities
    completed_order_value: Decimal
    quantity_sold: Decimal


# ---------------------------------------------------------
# BUYER REPORT SCHEMA
# Defines personal purchasing statistics for a buyer.
# ---------------------------------------------------------
class BuyerMarketplaceActivity(BaseModel):
    # Order statistics
    total_orders: int
    completed_orders: int

    # Completed purchase value and product quantities
    total_spent: Decimal
    quantity_purchased: Decimal

    # Number of distinct sellers supported through completed orders
    sellers_supported: int

# ---------------------------------------------------------
# FOOD RECOVERY REPORT
# Defines product quantities from completed orders.
# ---------------------------------------------------------
class FoodRecoveryItem(BaseModel):
    product_id: int
    product_name: str
    unit: str
    quantity_sold: Decimal

# ---------------------------------------------------------
# INVENTORY UTILIZATION REPORT
# Defines available and reserved product quantities.
# ---------------------------------------------------------
class InventoryUtilizationItem(BaseModel):
    product_id: int
    product_name: str
    quantity_available: Decimal
    quantity_reserved: Decimal
    unit: str
    best_before: date | None = None

# ---------------------------------------------------------
# REGIONAL IMPACT REPORT
# Defines completed marketplace activity by region.
# ---------------------------------------------------------
class RegionalImpactItem(BaseModel):
    city: str
    province: str
    unit: str
    completed_orders: int
    stores_involved: int
    quantity_sold: Decimal