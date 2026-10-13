# Get listings
from fastapi import APIRouter
from sqlalchemy import text

from app.core.db import engine

# Create a router for listing.
router = APIRouter(prefix="/api/listings", tags=["Listings"])

@router.get("")
def get_listings():
    # Select up to 100 listings with available stock.
    sql = text("""
        SELECT
            id,
            product,
            price,
            unit,
            quantity
        FROM listings
        WHERE quantity > 0
        ORDER BY id DESC
        LIMIT 100
    """)

    # Connect database and read the query results.
    with engine.connect() as connection:
        query_result = connection.execute(sql)
        # Map each row using column names as keys.
        mapping_result = query_result.mappings()
        # Get all rows.
        rows = mapping_result.all()

    # Convert rows to a Python dictionary.
    listings = []
    for row in rows:
        listings.append(dict(row))

    return listings
