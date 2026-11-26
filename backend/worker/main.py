# Event worker: the process that runs the event consumers
# Run it with: uv run python -m worker.main
#
# It connects to RabbitMQ, listens on one queue per handler (see app/events/subscriptions.py),
# and calls the handler for each event that arrives. It also runs two timed checks, which
# are event producers:
#   - reservation expiry, every 30 seconds: publishes OrderExpired
#   - best-before alerts, every 5 minutes: publishes ProductNearBestBefore
# It runs until you press Ctrl+C.
import asyncio
import logging

import anyio.to_thread

from app.core.config import settings
from app.core.db import ensure_connection
from app.events.bus import EventBus
from app.events.rabbitmq_bus import RabbitMQEventBus
from app.events.subscriptions import SUBSCRIPTIONS
from app.services import orders as orders_service
from app.services import products as products_service

logger = logging.getLogger("worker")

# How often to look for reservations whose one-hour deadline has passed.
EXPIRY_CHECK_SECONDS = 30
# How often to look for products close to their best-before date. Dates change once a day,
# so this does not need to be frequent.
BEST_BEFORE_CHECK_SECONDS = 300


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


def process_best_before_alerts(bus: EventBus) -> int:
    # Event producer: publish ProductNearBestBefore for every in-stock product that is close
    # to its best-before date and whose seller has not been warned about that date yet.
    # Returns how many sellers were warned.
    alerted = 0
    for product in products_service.list_products_nearing_best_before():
        # Handle each product on its own, so one failure cannot stop the others.
        try:
            products_service.alert_best_before(product, bus)
            alerted += 1
            logger.info("Product %s is near its best-before date %s", product["id"], product["best_before"])
        except Exception:
            logger.exception("Could not send best-before alert for product %s", product["id"])
    return alerted


async def run_every(seconds: int, job, bus: EventBus):
    # Run job(bus) now and then every `seconds`, until the worker stops.
    while True:
        try:
            # Run the database work in a worker thread so the event loop keeps handling
            # messages. anyio (not asyncio.to_thread) is needed so bus.publish() can hand
            # the publish back to the event loop.
            await anyio.to_thread.run_sync(job, bus)
        except Exception:
            logger.exception("Error in %s", job.__name__)

        await asyncio.sleep(seconds)


async def main():
    ensure_connection(logger)

    bus = RabbitMQEventBus(settings.rabbitmq_url)
    await bus.ensure_connection(SUBSCRIPTIONS, logger)
    timed_tasks = []
    try:
        await bus.consume(SUBSCRIPTIONS)
        timed_tasks = [
            asyncio.create_task(run_every(EXPIRY_CHECK_SECONDS, process_expired_reservations, bus)),
            asyncio.create_task(run_every(BEST_BEFORE_CHECK_SECONDS, process_best_before_alerts, bus)),
        ]
        for subscription in SUBSCRIPTIONS:
            logger.info("Listening for %s on %s", subscription.event_name, subscription.queue_name)
        logger.info("Worker ready. Press Ctrl+C to stop.")

        # Wait forever; messages are handled in the background as they arrive.
        await asyncio.Future()
    finally:
        for task in timed_tasks:
            task.cancel()
        # Wait for them to stop; their CancelledError is expected.
        await asyncio.gather(*timed_tasks, return_exceptions=True)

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
