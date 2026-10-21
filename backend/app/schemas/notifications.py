# Notification and event log response models
from datetime import datetime
from typing import Any

from pydantic import Field

from app.schemas.base import ApiModel


class Notification(ApiModel):
    # Same shape as the Notification type in frontend/src/data/mockData.ts.
    notification_id: int = Field(validation_alias="id")
    type: str
    message: str
    timestamp: datetime = Field(validation_alias="created_at")
    severity: str


class LoggedEvent(ApiModel):
    event_id: str
    name: str
    payload: dict[str, Any]
    occurred_at: datetime
    recorded_at: datetime
