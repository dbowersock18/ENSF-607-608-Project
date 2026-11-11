# Event worker: the process that runs the event consumers
# Run it with: uv run python -m worker.main
#
# It connects to RabbitMQ, listens on one queue per handler (see app/events/subscriptions.py),
# and calls the handler for each event that arrives. It runs until you press Ctrl+C.
import asyncio
import logging

from app.core.config import settings
from app.core.db import engine, ensure_connection
from app.events.handlers.inventory import expire_reservation
from app.repositories import orders as orders_repo
from app.events.rabbitmq_bus import RabbitMQEventBus
from app.events.subscriptions import SUBSCRIPTIONS

logger = logging.getLogger("worker")

def process_expired_reservations():
    # Find reservations whose one-hour deadline has passed.
    with engine.connect() as connection:
        expired_orders = orders_repo.get_expired_reservations(connection)

    # Process each expired reservation.
    for order in expired_orders:
        expire_reservation(order["id"])
        logger.info("Processed expiry check for order %s", order["id"])
        
#a recurring task that retrieves expired reservations and processes each one.
async def reservation_expiry_loop():
    while True:
        try:
            # Run synchronous database operations without blocking the event loop.
            await asyncio.to_thread(process_expired_reservations)

        except Exception:
            logger.exception("Error checking expired reservations")

        # Check again after 30 seconds.
        await asyncio.sleep(30)

async def main():
    ensure_connection(logger)

    bus = RabbitMQEventBus(settings.rabbitmq_url)
    await bus.ensure_connection(SUBSCRIPTIONS, logger)
    expiry_task = None
    try:
        await bus.consume(SUBSCRIPTIONS)
        expiry_task = asyncio.create_task(reservation_expiry_loop())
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
