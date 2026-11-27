from datetime import datetime
from decimal import Decimal
from typing import Literal

from app.schemas.base import ApiModel
from app.schemas.orders import OrderItem


class Receipt(ApiModel):
    order_id: int
    buyer_name: str
    store_id: int
    total_amount: Decimal
    issued_at: datetime
    # paid: charged by card online. paid_at_pickup: paid to the seller in person.
    # unrecorded: the order was placed before payments were recorded.
    payment_status: Literal["paid", "paid_at_pickup", "unrecorded"] = "unrecorded"
    payment_method: Literal["card", "pickup"] | None = None
    card_brand: str | None = None
    card_last4: str | None = None
    items: list[OrderItem]
