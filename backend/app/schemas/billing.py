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
    payment_status: Literal["unrecorded"] = "unrecorded"
    items: list[OrderItem]
