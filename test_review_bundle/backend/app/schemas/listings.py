# Listing request and response models
from decimal import Decimal

from pydantic import Field

from app.schemas.base import ApiModel


class ListingCreate(ApiModel):
    store_id: int = Field(gt=0)
    product_id: int = Field(gt=0)
    price: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    unit: str = Field(min_length=1, max_length=20)
    quantity: Decimal = Field(ge=0, max_digits=10, decimal_places=3)


class Listing(ApiModel):
    id: int
    store_id: int
    store_name: str
    product_id: int | None
    product: str
    price: float
    unit: str
    quantity: float
