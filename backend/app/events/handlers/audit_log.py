# Audit consumer
# Subscribed to every event. Records each one in the event_log table, which the
# GET /api/events endpoint shows: a history of everything that flowed through the broker.
from app.core.db import engine
from app.events.bus import EventBus
from app.events.definitions import Event
from app.repositories import event_log as event_log_repo


def record_event(event: Event, bus: EventBus) -> None:
    with engine.begin() as connection:
        event_log_repo.insert_event(connection, event)
