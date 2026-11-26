# Notification and event log endpoints
# Notifications are created by the notification consumer (app/events/handlers/notifications.py).
# GET /api/notifications/stream pushes new ones to the browser as they are created.
from collections.abc import AsyncIterable

from fastapi import APIRouter, Depends, HTTPException
from fastapi.sse import EventSourceResponse, ServerSentEvent

from app.core.db import engine
from app.core.security import get_current_admin, get_current_user
from app.events.push import CLOSE, hub
from app.repositories import event_log as event_log_repo
from app.repositories import notifications as notifications_repo
from app.schemas.notifications import LoggedEvent, Notification, UnreadCount

router = APIRouter(prefix="/api", tags=["Notifications"])


@router.get("/notifications", response_model=list[Notification])
def list_notifications(user: dict = Depends(get_current_user)):
    # The signed-in user's latest notifications, newest first.
    with engine.connect() as connection:
        return notifications_repo.list_notifications(connection, user["id"])


@router.get("/notifications/unread-count", response_model=UnreadCount)
def unread_count(user: dict = Depends(get_current_user)):
    # For the unread badge.
    with engine.connect() as connection:
        return {"unread_count": notifications_repo.count_unread(connection, user["id"])}


# Registered before /notifications/{notification_id} routes, so "stream" is not read as an id.
@router.get("/notifications/stream", response_class=EventSourceResponse)
async def stream_notifications(user: dict = Depends(get_current_user)) -> AsyncIterable[ServerSentEvent]:
    # Server-Sent Events: the connection stays open and each new notification for this user
    # is sent as an event named "notification", in the same JSON shape as GET /api/notifications.
    # FastAPI sends a keep-alive comment every 15 seconds while nothing happens.
    queue = hub.connect(user["id"])
    try:
        while not hub.closing:
            notification = await queue.get()
            if notification is CLOSE:
                # The server is shutting down; the browser will reconnect.
                break
            yield ServerSentEvent(
                event="notification",
                # raw_data, not data: FastAPI JSON-encodes `data` again, which would send a
                # quoted string and the browser would see no fields (empty pop-ups).
                raw_data=Notification.model_validate(notification).model_dump_json(by_alias=True),
            )
    finally:
        # The browser closed the tab or lost its connection.
        hub.disconnect(user["id"], queue)


@router.post("/notifications/read-all", response_model=UnreadCount)
def mark_all_read(user: dict = Depends(get_current_user)):
    with engine.begin() as connection:
        notifications_repo.mark_all_read(connection, user["id"])
    return {"unread_count": 0}


@router.post("/notifications/{notification_id}/read", response_model=Notification)
def mark_read(notification_id: int, user: dict = Depends(get_current_user)):
    with engine.begin() as connection:
        if not notifications_repo.mark_read(connection, user["id"], notification_id):
            raise HTTPException(status_code=404, detail="Notification not found")
        return notifications_repo.get_notification(connection, notification_id)


@router.get("/events", response_model=list[LoggedEvent])
def list_events(user: dict = Depends(get_current_admin)):
    # Every event recorded by the audit consumer, newest first. Admins only, because
    # payloads include other users' orders and requests.
    with engine.connect() as connection:
        return event_log_repo.list_events(connection)
