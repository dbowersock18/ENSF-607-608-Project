# delivery response model
from datetime import datetime
from typing import Literal

from app.schemas.base import ApiModel


class Delivery(ApiModel):
    id: int
    order_id: int
    method: Literal["pickup"]
    status: Literal["pending", "ready_for_pickup", "picked_up", "cancelled"]
    pickup_store_name: str
    pickup_address: str
    picked_up_at: datetime | None
