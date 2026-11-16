# Event worker: the process that runs the event consumers
# Run it with: uv run python -m worker.main
#
# It connects to RabbitMQ, listens on one queue per handler (see app/events/subscriptions.py),
# and calls the handler for each event that arrives. It also runs the reservation expiry
# check every 30 seconds, which publishes OrderExpired events. It runs until you press Ctrl+C.
import asyncio
import logging

import anyio.to_thread

from app.core.config import settings
from app.core.db import ensure_connection
from app.events.bus import EventBus
from app.events.rabbitmq_bus import RabbitMQEventBus
from app.events.subscriptions import SUBSCRIPTIONS
from app.services import orders as orders_service

logger = logging.getLogger("worker")

# How often to look for reservations whose one-hour deadline has passed.
EXPIRY_CHECK_SECONDS = 30


def process_expired_reservations(bus: EventBus) -> int:
    # Event producer: expire every overdue reservation and publish OrderExpired for each.
    # The inventory consumer then returns the stock; notifications tell buyer and seller.
    # Returns how many orders were expired.
    expired = 0
    for order_id in orders_service.list_expired_reservation_ids():
        # Handle each order on its own, so one failing order cannot stop the others.
        try:
            if orders_service.expire_order(order_id, bus):
                expired += 1
                logger.info("Reservation for order %s expired", order_id)
        except Exception:
            logger.exception("Could not expire order %s", order_id)
    return expired


async def reservation_expiry_loop(bus: EventBus):
    while True:
        try:
            # Run the database work in a worker thread so the event loop keeps handling
            # messages. anyio (not asyncio.to_thread) is needed so bus.publish() can hand
            # the publish back to the event loop.
            await anyio.to_thread.run_sync(process_expired_reservations, bus)
        except Exception:
            logger.exception("Error checking expired reservations")

        await asyncio.sleep(EXPIRY_CHECK_SECONDS)


async def main():
    ensure_connection(logger)

    bus = RabbitMQEventBus(settings.rabbitmq_url)
    await bus.ensure_connection(SUBSCRIPTIONS, logger)
    expiry_task = None
    try:
        await bus.consume(SUBSCRIPTIONS)
        expiry_task = asyncio.create_task(reservation_expiry_loop(bus))
        for subscription in SUBSCRIPTIONS:
            logger.info("Listening for %s on %s", subscription.event_name, subscription.queue_name)
        logger.info("Worker ready. Press Ctrl+C to stop.")

        # Wait forever; messages are handled in the background as they arrive.
        await asyncio.Future()
    finally:
        if expiry_task is not None:
            expiry_task.cancel()
            try:
                await expiry_task
            except asyncio.CancelledError:
                pass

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
