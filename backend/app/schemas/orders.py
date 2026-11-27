# Order request and response models
from datetime import datetime, timezone
from decimal import Decimal
from typing import Literal

from pydantic import Field, field_validator, model_validator

from app.schemas.base import ApiModel
from app.schemas.deliveries import Delivery

class OrderItemInput(ApiModel):
    product_id: int = Field(gt=0)
    quantity: Decimal = Field(gt=0, max_digits=10, decimal_places=3)

class PaymentInput(ApiModel):
    # "card": charged online through the mock gateway once the stock is reserved.
    # "pickup": the buyer pays the seller in person.
    method: Literal["card", "pickup"]
    # Card details are checked and swapped for a token when the order is placed
    # (app/services/payment_gateway.py). They are never stored.
    card_number: str | None = Field(default=None, max_length=30)
    expiry: str | None = Field(default=None, max_length=10)
    cvc: str | None = Field(default=None, max_length=10)


class OrderCreate(ApiModel):
    # Optional: the store is worked out from the products. If given, it must match them.
    store_id: int | None = Field(default=None, gt=0)
    items: list[OrderItemInput] = Field(min_length=1, max_length=50)
    # Optional: orders without a payment are paid at pickup.
    payment: PaymentInput | None = None
    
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


class Payment(ApiModel):
    method: Literal["card", "pickup"]
    status: Literal["pending", "paid", "declined", "refunded", "cancelled", "pay_at_pickup"]
    card_brand: str | None = None
    card_last4: str | None = None
    failure_reason: str | None = None


class Order(ApiModel):
    order_id: int = Field(validation_alias="id")
    buyer_name: str
    buyer_user_id: int
    store_id: int
    total_amount: Decimal
    items: list[OrderItem]
    # placed -> reserved or cancelled (inventory consumer), reserved -> payment-failed
    # (payment consumer), then completed, cancelled or expired.
    status: str
    status_reason: str | None
    created_at: datetime
    updated_at: datetime
    delivery: Delivery | None = None
    # None for orders placed before payments were recorded.
    payment: Payment | None = None

    # Stock reservation timestamps.
    reserved_at: datetime | None = None
    reservation_expires_at: datetime | None = None

    @field_validator("reserved_at", "reservation_expires_at")
    @classmethod
    def mark_as_utc(cls, value):
        # MySQL DATETIME has no time zone; the database session runs in UTC (see
        # app/core/db.py). Mark the value as UTC so the JSON ends in "Z" and browsers
        # in any time zone count down to the right moment.
        if value is not None and value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value


class AdminOrder(Order):
    # What admins see: the order plus the store it was placed with.
    store_name: str
    seller_user_id: int
