# Order request and response models
from datetime import datetime
from decimal import Decimal

from pydantic import Field

from app.schemas.base import ApiModel

class OrderItemInput(ApiModel):
    product_id: int = Field(gt=0)
    quantity: Decimal = Field(gt=0, max_digits=10, decimal_places=3)

class OrderCreate(ApiModel):
    store_id: int = Field(gt=0)
    items: list[OrderItemInput] = Field(min_length=1, max_length=50)

class OrderItem(ApiModel):
    product_id: int
    product_name: str
    quantity: Decimal
    unit_price: Decimal
    unit: str
    # The total price for this item (unit_price * quantity)
    line_total: Decimal

class Order(ApiModel):
    order_id: int = Field(validation_alias="id")
    buyer_name: str
    buyer_user_id: int
    store_id: int
    total_amount: Decimal
    items: list[OrderItem]
    # placed -> reserved or cancelled, updated by the inventory consumer.
    status: str
    status_reason: str | None
    created_at: datetime
    updated_at: datetime
