# Notification and event log endpoints
# Both read data written by event consumers, so they show the result of each event flow.
from fastapi import APIRouter

from app.core.db import engine
from app.repositories import event_log as event_log_repo
from app.repositories import notifications as notifications_repo
from app.schemas.notifications import LoggedEvent, Notification

router = APIRouter(prefix="/api", tags=["Notifications"])


@router.get("/notifications", response_model=list[Notification])
def list_notifications():
    # Newest first. Created by the notification consumer.
    with engine.connect() as connection:
        return notifications_repo.list_notifications(connection)


@router.get("/events", response_model=list[LoggedEvent])
def list_events():
    # Every event recorded by the audit consumer, newest first.
    with engine.connect() as connection:
        return event_log_repo.list_events(connection)
