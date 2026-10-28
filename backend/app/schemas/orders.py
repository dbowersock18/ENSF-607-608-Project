# Order request and response models
from datetime import datetime
from decimal import Decimal

from pydantic import Field

from app.schemas.base import ApiModel


class OrderCreate(ApiModel):
    listing_id: int
    buyer_name: str = Field(min_length=1, max_length=100)
    quantity: Decimal = Field(gt=0, max_digits=10, decimal_places=3)


class Order(ApiModel):
    order_id: int = Field(validation_alias="id")
    listing_id: int
    buyer_name: str
    quantity: float
    # placed -> reserved or cancelled, updated by the inventory consumer.
    status: str
    status_reason: str | None
    created_at: datetime
    updated_at: datetime
