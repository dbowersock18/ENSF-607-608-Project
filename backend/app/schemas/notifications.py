# Notification and event log response models
from datetime import datetime, timezone
from typing import Any

from pydantic import Field, field_validator

from app.schemas.base import ApiModel


class Notification(ApiModel):
    # Same shape as the Notification type in frontend/src/data/Data.ts.
    notification_id: int = Field(validation_alias="id")
    type: str
    title: str
    message: str
    # Frontend page the notification opens, e.g. "/buyer".
    link: str | None = None
    severity: str
    is_read: bool
    timestamp: datetime = Field(validation_alias="created_at")

    @field_validator("timestamp")
    @classmethod
    def mark_as_utc(cls, value):
        # The database session runs in UTC (app/core/db.py); say so in the JSON ("Z"),
        # so browsers show the time in the user's own time zone.
        return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


class UnreadCount(ApiModel):
    unread_count: int


class LoggedEvent(ApiModel):
    event_id: str
    name: str
    payload: dict[str, Any]
    occurred_at: datetime
    recorded_at: datetime
