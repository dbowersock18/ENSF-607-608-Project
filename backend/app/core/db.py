# Database connection
from sqlalchemy import create_engine, make_url, text
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import settings


def create_db_engine(database_url):
    # Hosted MySQL (e.g. Aiven) adds "?ssl-mode=REQUIRED" to the URL.
    # PyMySQL does not understand that option, so remove it and turn on SSL ourselves.
    url = make_url(database_url)
    ssl_mode = url.query.get("ssl-mode", "").upper()
    url = url.difference_update_query(["ssl-mode"])

    # Every session uses UTC, so CURRENT_TIMESTAMP and DATETIME columns are always UTC,
    # whatever time zone the MySQL server or the developer's machine is in.
    connect_args = {"init_command": "SET time_zone = '+00:00'"}
    if ssl_mode and ssl_mode != "DISABLED":
        # Encrypt the connection. Like MySQL's REQUIRED mode, the server certificate is not verified.
        connect_args["ssl"] = {"check_hostname": False, "verify_mode": False}

    return create_engine(url, connect_args=connect_args, pool_pre_ping=True)


# Create a database engine from the URL in backend/.env.
engine = create_db_engine(settings.database_url)


def check_connection():
    # Run a trivial query to confirm the database is reachable.
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))


def ensure_connection(logger):
    # Used at startup by the API and the worker: stop if the database cannot be reached.
    # The URL is logged with the password hidden.
    database = engine.url.render_as_string(hide_password=True)
    try:
        check_connection()
    except SQLAlchemyError as error:
        logger.error("Could not connect to the database at %s: %s", database, error.orig)
        raise RuntimeError("Database connection failed. Check DATABASE_URL in backend/.env.") from None

    logger.info("Connected to the database at %s", database)
