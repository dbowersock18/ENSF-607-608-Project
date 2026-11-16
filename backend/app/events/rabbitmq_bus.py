# RabbitMQ event bus: the event channel used when the system runs
#
# Topology:
#   - One topic exchange, "marketplace.events". Producers publish every event to it,
#     using the event name (e.g. "OrderPlaced") as the routing key.
#   - One durable queue per handler, bound to the event names that handler subscribes to.
#     RabbitMQ copies each event into every queue bound to it, so several consumers
#     can react to the same event independently.
#
# Both the API and the worker declare this topology on startup. Events published while
# the worker is stopped wait in their queues until it starts again.
import logging
from functools import partial
from urllib.parse import urlsplit

import aio_pika
import anyio.from_thread
import anyio.to_thread
from aio_pika.abc import AbstractIncomingMessage

from app.events.bus import EventBus, Subscription
from app.events.definitions import Event

EXCHANGE_NAME = "marketplace.events"

logger = logging.getLogger(__name__)


class RabbitMQEventBus(EventBus):
    def __init__(self, url: str, exchange_name: str = EXCHANGE_NAME):
        self.url = url
        self.exchange_name = exchange_name
        self.connection = None
        self.channel = None
        self.exchange = None

    @property
    def host(self) -> str:
        # Host only, so logs never show the password.
        return urlsplit(self.url).hostname or "?"

    async def connect(self, subscriptions: list[Subscription]) -> None:
        if not self.url or "<" in self.url:
            raise RuntimeError("RABBITMQ_URL is not set in backend/.env.")

        # A robust connection reconnects automatically if the network drops.
        self.connection = await aio_pika.connect_robust(self.url, timeout=15)
        self.channel = await self.connection.channel()
        # Hand each consumer at most 10 unacknowledged messages at a time.
        await self.channel.set_qos(prefetch_count=10)

        # Durable: the exchange and queues survive a broker restart.
        self.exchange = await self.channel.declare_exchange(
            self.exchange_name, aio_pika.ExchangeType.TOPIC, durable=True
        )
        for subscription in subscriptions:
            queue = await self.channel.declare_queue(subscription.queue_name, durable=True)
            await queue.bind(self.exchange, routing_key=subscription.event_name)

    async def ensure_connection(self, subscriptions: list[Subscription], logger) -> None:
        # Used at startup by the API and the worker: stop if RabbitMQ cannot be reached.
        try:
            await self.connect(subscriptions)
        except Exception as error:
            logger.error("Could not connect to RabbitMQ at %s: %s", self.host, error)
            raise RuntimeError("RabbitMQ connection failed. Check RABBITMQ_URL in backend/.env.") from None

        logger.info("Connected to RabbitMQ at %s", self.host)

    async def close(self) -> None:
        if self.connection is not None:
            await self.connection.close()

    async def publish_async(self, event: Event) -> None:
        message = aio_pika.Message(
            body=event.to_json(),
            content_type="application/json",
            message_id=str(event.event_id),
            # Persistent: stored on disk, so it survives a broker restart.
            delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
        )
        # The channel waits for RabbitMQ to confirm it has received the message.
        await self.exchange.publish(message, routing_key=event.name, mandatory=False)
        logger.info("Published %s %s", event.name, event.event_id)

    def publish(self, event: Event) -> None:
        # Services and handlers are ordinary (synchronous) functions that run in worker
        # threads. This hands the publish over to the event loop and waits for it to finish.
        anyio.from_thread.run(self.publish_async, event)

    async def consume(self, subscriptions: list[Subscription]) -> None:
        # Start delivering messages from each handler's queue to that handler.
        # A handler subscribed to several events has one queue, so start one consumer per queue.
        started = set()
        for subscription in subscriptions:
            if subscription.queue_name in started:
                continue
            started.add(subscription.queue_name)
            queue = await self.channel.get_queue(subscription.queue_name)
            await queue.consume(partial(self._on_message, subscription))

    async def consume_live(self, event_name: str, callback) -> None:
        # Deliver one event type to an async callback in this process only, e.g. the API's
        # live notification push. Unlike consume(), the queue is temporary: RabbitMQ names
        # it, only this connection can use it, and it is deleted when the process stops.
        # Every running API process gets its own copy, and nothing piles up while it is down.
        queue = await self.channel.declare_queue(exclusive=True, auto_delete=True)
        await queue.bind(self.exchange, routing_key=event_name)

        async def on_message(message: AbstractIncomingMessage) -> None:
            try:
                await callback(Event.from_json(message.body))
            except Exception:
                logger.exception("Live consumer failed for message %s", message.message_id)
            # Live updates are best effort: acknowledge either way, never redeliver.
            await message.ack()

        await queue.consume(on_message)

    async def _on_message(self, subscription: Subscription, message: AbstractIncomingMessage) -> None:
        queue = subscription.queue_name
        try:
            event = Event.from_json(message.body)
            logger.info("%s received %s %s", queue, event.name, event.event_id)
            # Handlers use the database, which blocks, so run them in a worker thread.
            await anyio.to_thread.run_sync(subscription.handler, event, self)
        except Exception:
            # Remove the message so one bad event cannot block the queue.
            # A dead-letter queue could keep failed messages for inspection instead.
            logger.exception("%s failed to process message %s", queue, message.message_id)
            await message.reject(requeue=False)
            return

        # Acknowledge only after the handler succeeded. If the worker crashes before this,
        # RabbitMQ delivers the message again, so handlers must be safe to run twice.
        await message.ack()
