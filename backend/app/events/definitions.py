# Event definitions
# An event records something that has already happened, so names are in the past tense.
# Every event published in the system is listed here and in Docs/architecture/event-catalog.md.
from datetime import datetime, timezone
from enum import StrEnum
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class EventName(StrEnum):
    # The name is also the RabbitMQ routing key, and the "type" shown on notifications.
    LISTING_CREATED = "ListingCreated"
    ORDER_PLACED = "OrderPlaced"
    ORDER_RESERVED = "OrderReserved"
    ORDER_REJECTED = "OrderRejected"
    ORDER_COMPLETED = "OrderCompleted"
    ORDER_CANCELLED = "OrderCancelled"
    ORDER_EXPIRED = "OrderExpired"
    # Published by the payment consumer after charging a card order whose stock is reserved.
    # PaymentFailed makes the inventory consumer release the stock again.
    PAYMENT_SUCCEEDED = "PaymentSucceeded"
    PAYMENT_FAILED = "PaymentFailed"
    ITEM_REQUEST_CREATED = "ItemRequestCreated"
    ITEM_REQUEST_MATCHED = "ItemRequestMatched"
    # Published by the worker's best-before check when an in-stock product is close to
    # its best-before date, so the seller can promote it before it goes to waste.
    PRODUCT_NEAR_BEST_BEFORE = "ProductNearBestBefore"
    # Published by the notification consumer for each notification it saves. The API
    # pushes it to the recipient's open browser tab (see app/events/push.py).
    NOTIFICATION_CREATED = "NotificationCreated"


def utc_now():
    return datetime.now(timezone.utc)


class Event(BaseModel):
    # Unique id, so consumers can recognise an event they have already processed.
    # Usually random; a consumer may pass a fixed id so that redelivery produces the same event.
    event_id: UUID = Field(default_factory=uuid4)
    name: EventName
    occurred_at: datetime = Field(default_factory=utc_now)
    # Event data. Values must be JSON-friendly; decimals are sent as strings to avoid rounding.
    payload: dict[str, Any]

    def to_json(self) -> bytes:
        # Message body sent through RabbitMQ.
        return self.model_dump_json().encode()

    @classmethod
    def from_json(cls, body: bytes) -> "Event":
        # Rebuild the event on the consumer side.
        return cls.model_validate_json(body)
