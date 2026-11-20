import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import SQLAlchemyError

from app.api.routes import item_requests, listings, notifications, orders, products, promotions, stores, users, admin, reviews, reports
from app.api.routes import shopping_carts
from app.core.config import settings
from app.core.db import check_connection, ensure_connection
from app.events.definitions import EventName
from app.events.push import hub
from app.events.rabbitmq_bus import RabbitMQEventBus
from app.events.subscriptions import SUBSCRIPTIONS

# Use uvicorn's logger so messages appear in the server output.
logger = logging.getLogger("uvicorn.error")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Runs once at startup: stop the server if the database or RabbitMQ cannot be reached.
    ensure_connection(logger)

    # Connecting also creates the exchange and queues, so events published before
    # the worker starts wait in their queues instead of being lost.
    bus = RabbitMQEventBus(settings.rabbitmq_url)
    await bus.ensure_connection(SUBSCRIPTIONS, logger)
    app.state.bus = bus

    # Push each new notification to the recipient's open browser tabs as it is created.
    await bus.consume_live(EventName.NOTIFICATION_CREATED, hub.handle_event)
    hub.close_on_shutdown()

    yield

    # Runs once at shutdown.
    await bus.close()


app = FastAPI(title="Virtual Market Place", lifespan=lifespan)

# Allow the Vite dev server to call the API
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
    "http://localhost:5173",
    "http://localhost:4173",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/health")
def health():
    return {"status": "ok"}

@app.get("/api/health/db")
def health_db():
    # Report whether the API can reach the database.
    try:
        check_connection()
    except SQLAlchemyError:
        raise HTTPException(status_code=503, detail="Database unavailable")
    return {"status": "ok", "database": "connected"}

app.include_router(users.router)
app.include_router(stores.router)
app.include_router(products.router)
app.include_router(promotions.router)
app.include_router(item_requests.router)
app.include_router(reviews.router)
app.include_router(listings.router)
app.include_router(orders.router)
app.include_router(shopping_carts.router)
app.include_router(notifications.router)
app.include_router(admin.router)
app.include_router(reports.router)
