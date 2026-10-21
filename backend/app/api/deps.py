# Shared route dependencies
from fastapi import Request

from app.events.bus import EventBus


def get_bus(request: Request) -> EventBus:
    # The event bus is created at startup in app/main.py.
    # Tests replace this dependency with an in-memory bus.
    return request.app.state.bus
