# RabbitMQ event bus test: publish through the real broker and receive it in a consumer
# Uses a temporary exchange and queue, deleted afterwards, so it never touches the
# queues used by the running system. Skipped if RABBITMQ_URL is not set.
import asyncio
import threading
from uuid import uuid4

import pytest

from app.core.config import settings
from app.events.bus import Subscription
from app.events.definitions import Event, EventName
from app.events.rabbitmq_bus import RabbitMQEventBus

pytestmark = pytest.mark.skipif(
    not settings.rabbitmq_url or "<" in settings.rabbitmq_url,
    reason="RABBITMQ_URL is not set in backend/.env",
)


def test_event_travels_through_rabbitmq_to_consumer():
    asyncio.run(publish_and_receive())


async def publish_and_receive():
    received = []
    done = threading.Event()

    def handler(event, bus):
        received.append(event)
        done.set()

    # A unique handler name gives a unique queue name.
    handler.__name__ = f"test_{uuid4().hex[:8]}"
    subscription = Subscription(EventName.ORDER_PLACED, handler)
    bus = RabbitMQEventBus(settings.rabbitmq_url, exchange_name=f"test.{uuid4().hex[:8]}")

    await bus.connect([subscription])
    try:
        await bus.consume([subscription])
        sent = Event(name=EventName.ORDER_PLACED, payload={"order_id": 1})
        await bus.publish_async(sent)

        # Wait up to 10 seconds for the consumer to receive it.
        for _ in range(100):
            if done.is_set():
                break
            await asyncio.sleep(0.1)

        assert received == [sent]
    finally:
        queue = await bus.channel.get_queue(subscription.queue_name)
        await queue.delete(if_unused=False, if_empty=False)
        await bus.exchange.delete()
        await bus.close()


def test_live_consumer_receives_events_on_a_temporary_queue():
    # This is how the API receives NotificationCreated for live push.
    asyncio.run(publish_and_receive_live())


async def publish_and_receive_live():
    received = []
    done = asyncio.Event()

    async def callback(event):
        received.append(event)
        done.set()

    bus = RabbitMQEventBus(settings.rabbitmq_url, exchange_name=f"test.{uuid4().hex[:8]}")
    await bus.connect([])
    try:
        await bus.consume_live(EventName.NOTIFICATION_CREATED, callback)
        sent = Event(name=EventName.NOTIFICATION_CREATED, payload={"user_id": 2, "notification": {"id": 1}})
        await bus.publish_async(sent)

        await asyncio.wait_for(done.wait(), timeout=10)
        assert received == [sent]
    finally:
        # The temporary queue is deleted automatically when the connection closes.
        await bus.exchange.delete()
        await bus.close()
