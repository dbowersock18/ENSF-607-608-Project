# Notification and event log endpoints
# Both read data written by event consumers, so they show the result of each event flow.
from fastapi import APIRouter, Depends

from app.core.db import engine
from app.core.security import get_current_admin, get_current_user
from app.repositories import event_log as event_log_repo
from app.repositories import notifications as notifications_repo
from app.schemas.notifications import LoggedEvent, Notification

router = APIRouter(prefix="/api", tags=["Notifications"])


@router.get("/notifications", response_model=list[Notification])
def list_notifications(user: dict = Depends(get_current_user)):
    # The signed-in user's notifications, newest first. Created by the notification consumer.
    with engine.connect() as connection:
        return notifications_repo.list_notifications(connection, user["id"])


@router.get("/events", response_model=list[LoggedEvent])
def list_events(user: dict = Depends(get_current_admin)):
    # Every event recorded by the audit consumer, newest first. Admins only, because
    # payloads include other users' orders and requests.
    with engine.connect() as connection:
        return event_log_repo.list_events(connection)
