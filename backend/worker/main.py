# Event worker: the process that runs the event consumers
# Run it with: uv run python -m worker.main
#
# It connects to RabbitMQ, listens on one queue per handler (see app/events/subscriptions.py),
# and calls the handler for each event that arrives. It runs until you press Ctrl+C.
import asyncio
import logging

from app.core.config import settings
from app.core.db import ensure_connection
from app.events.rabbitmq_bus import RabbitMQEventBus
from app.events.subscriptions import SUBSCRIPTIONS

logger = logging.getLogger("worker")


async def main():
    ensure_connection(logger)

    bus = RabbitMQEventBus(settings.rabbitmq_url)
    await bus.ensure_connection(SUBSCRIPTIONS, logger)

    try:
        await bus.consume(SUBSCRIPTIONS)
        for subscription in SUBSCRIPTIONS:
            logger.info("Listening for %s on %s", subscription.event_name, subscription.queue_name)
        logger.info("Worker ready. Press Ctrl+C to stop.")

        # Wait forever; messages are handled in the background as they arrive.
        await asyncio.Future()
    finally:
        await bus.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    # Hide aio-pika's connection details; keep our own messages.
    logging.getLogger("aio_pika").setLevel(logging.WARNING)
    logging.getLogger("aiormq").setLevel(logging.WARNING)
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Worker stopped.")
    except RuntimeError as error:
        # Startup failed; the reason was logged above.
        logger.error("%s", error)
        raise SystemExit(1)
