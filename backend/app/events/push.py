# Live notification push (runs inside the API process)
#
# Flow:  notification consumer (worker) saves a notification
#        -> publishes NotificationCreated
#        -> RabbitMQ delivers it to this API process (its own temporary queue)
#        -> NotificationHub.handle_event() puts it on the recipient's open streams
#        -> GET /api/notifications/stream sends it to the browser (Server-Sent Events)
#
# The hub only knows about browsers connected to this API process. A user with no open
# tab misses the push, but nothing is lost: the notification is in the database and
# shows up the next time they load GET /api/notifications.
import asyncio
import logging
import signal
from collections import defaultdict

from app.events.definitions import Event

logger = logging.getLogger(__name__)

# Put on a stream's queue to tell it to finish.
CLOSE = None


class NotificationHub:
    def __init__(self):
        # user id -> one queue per open stream (a user may have several tabs open)
        self.listeners: dict[int, set[asyncio.Queue]] = defaultdict(set)
        self.closing = False

    def connect(self, user_id: int) -> asyncio.Queue:
        queue: asyncio.Queue = asyncio.Queue(maxsize=100)
        self.listeners[user_id].add(queue)
        return queue

    def disconnect(self, user_id: int, queue: asyncio.Queue) -> None:
        self.listeners[user_id].discard(queue)
        if not self.listeners[user_id]:
            del self.listeners[user_id]

    def close_all(self) -> None:
        # End every open stream. The browser reconnects to the next server automatically.
        self.closing = True
        for queues in self.listeners.values():
            for queue in queues:
                try:
                    queue.put_nowait(CLOSE)
                except asyncio.QueueFull:
                    pass  # the stream sees hub.closing after its next message

    def close_on_shutdown(self) -> None:
        # When the server is told to stop (Ctrl+C, or a code reload in development), uvicorn
        # waits for open connections to finish first. A live stream never finishes on its own,
        # so without this the server would hang. Call once at startup: it chains onto uvicorn's
        # own signal handlers and closes the streams before uvicorn starts waiting.
        loop = asyncio.get_running_loop()
        for sig in (signal.SIGINT, signal.SIGTERM):
            previous = signal.getsignal(sig)
            if not callable(previous):
                continue

            def handler(signum, frame, previous=previous):
                loop.call_soon_threadsafe(self.close_all)
                previous(signum, frame)

            try:
                signal.signal(sig, handler)
            except ValueError:
                # Signals can only be set from the main thread (e.g. not under some test runners).
                return

    async def handle_event(self, event: Event) -> None:
        # Called for every NotificationCreated event this API process receives.
        user_id = event.payload["user_id"]
        for queue in list(self.listeners.get(user_id, ())):
            try:
                queue.put_nowait(event.payload["notification"])
            except asyncio.QueueFull:
                # A stalled tab; it will catch up when it reloads the list.
                logger.warning("Dropped a live notification for user %s: stream is full", user_id)


# One hub per API process.
hub = NotificationHub()
