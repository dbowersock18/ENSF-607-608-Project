# Database connection tests
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.db import engine
from app.main import app


def test_database_accepts_queries():
    # The engine can connect and run a simple query.
    with engine.connect() as connection:
        result = connection.execute(text("SELECT 1")).scalar()

    assert result == 1


def test_health_db_endpoint_reports_connected():
    # The health endpoint confirms the API can reach the database.
    client = TestClient(app)

    response = client.get("/api/health/db")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "connected"}
