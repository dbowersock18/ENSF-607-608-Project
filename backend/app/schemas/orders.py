# Order request and response models
from datetime import datetime
from decimal import Decimal

from pydantic import Field, model_validator

from app.schemas.base import ApiModel

class OrderItemInput(ApiModel):
    product_id: int = Field(gt=0)
    quantity: Decimal = Field(gt=0, max_digits=10, decimal_places=3)

class OrderCreate(ApiModel):
    # Optional: the store is worked out from the products. If given, it must match them.
    store_id: int | None = Field(default=None, gt=0)
    items: list[OrderItemInput] = Field(min_length=1, max_length=50)
    
    @model_validator(mode="after")
    def validate_items(self):
        product_ids = [item.product_id for item in self.items]
        if len(product_ids) != len(set(product_ids)):
            raise ValueError("Each product can appear only once in an order")

        return self
    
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

    # Stock reservation timestamps.
    reserved_at: datetime | None = None
    reservation_expires_at: datetime | None = None
