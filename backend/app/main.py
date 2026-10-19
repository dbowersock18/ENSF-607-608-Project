import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import SQLAlchemyError

from app.api.routes import users, listings
from app.core.db import check_connection, engine

# Use uvicorn's logger so messages appear in the server output.
logger = logging.getLogger("uvicorn.error")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Runs once at startup: stop the server if the database cannot be reached.
    # The URL is logged with the password hidden.
    database = engine.url.render_as_string(hide_password=True)
    try:
        check_connection()
    except SQLAlchemyError as error:
        logger.error("Could not connect to the database at %s: %s", database, error.orig)
        raise RuntimeError("Database connection failed. Check DATABASE_URL in backend/.env.") from None

    logger.info("Connected to the database at %s", database)
    yield


app = FastAPI(title="Virtual Market Place", lifespan=lifespan)

# Allow the Vite dev server to call the API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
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
app.include_router(listings.router)
