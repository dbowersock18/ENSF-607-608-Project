# Database connection tests
from sqlalchemy import text


def test_database_accepts_queries(db):
    # The engine can connect and run a simple query.
    with db.connect() as connection:
        result = connection.execute(text("SELECT 1")).scalar()

    assert result == 1


def test_health_db_endpoint_reports_connected(client):
    # The health endpoint confirms the API can reach the database.
    response = client.get("/api/health/db")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "connected"}
