# Event bus: the channel between event producers and event consumers
# Producers (services) call bus.publish(event). Consumers (handlers) are registered
# in app/events/subscriptions.py. There are two implementations of the same interface:
#   - RabbitMQEventBus (app/events/rabbitmq_bus.py): used when the system runs.
#   - InMemoryEventBus (below): used by tests; delivers events immediately, no broker needed.
from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass

from app.events.definitions import Event

# Subscribe to this name to receive every event (RabbitMQ topic wildcard).
ALL_EVENTS = "#"

# A handler receives the event and the bus, so it can publish follow-up events.
Handler = Callable[[Event, "EventBus"], None]


@dataclass(frozen=True)
class Subscription:
    # Which event the handler listens to, and the handler itself.
    event_name: str
    handler: Handler

    @property
    def queue_name(self) -> str:
        # Each handler gets its own queue, e.g. "marketplace.inventory.reserve_stock".
        # A handler subscribed to several events shares one queue for all of them.
        module = self.handler.__module__.rsplit(".", 1)[-1]
        return f"marketplace.{module}.{self.handler.__name__}"

    def matches(self, event: Event) -> bool:
        return self.event_name in (ALL_EVENTS, event.name)


class EventBus(ABC):
    @abstractmethod
    def publish(self, event: Event) -> None:
        """Send an event to every consumer subscribed to it."""


class InMemoryEventBus(EventBus):
    def __init__(self, subscriptions: list[Subscription]):
        self.subscriptions = subscriptions
        # Every event published, in order. Tests use this to check what happened.
        self.published: list[Event] = []

    def publish(self, event: Event) -> None:
        self.published.append(event)
        # Call each matching handler straight away, in the same thread.
        for subscription in self.subscriptions:
            if subscription.matches(event):
                subscription.handler(event, self)

    def names(self, include_notifications=False) -> list[str]:
        # Names of the published events, e.g. ["OrderPlaced", "OrderReserved"].
        # NotificationCreated (one per notification saved) is left out unless asked for,
        # so tests can check the business event flow without counting notifications.
        return [
            event.name for event in self.published
            if include_notifications or event.name != "NotificationCreated"
        ]
