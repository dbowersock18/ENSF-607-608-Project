
from app.main import app
from app.core.security import get_current_market_user


SELLER = {
    "id": 1,
    "username": "test_seller",
    "email": "seller@example.com",
    "role": "seller",
    "is_active": True,
}

BUYER = {
    "id": 2,
    "username": "test_buyer",
    "email": "buyer@example.com",
    "role": "buyer",
    "is_active": True,
}

ADMIN = {
    "id": 3,
    "username": "test_admin",
    "email": "admin@example.com",
    "role": "admin",
    "is_active": True,
}

def test_marketplace_activity_report(client):
    app.dependency_overrides[get_current_market_user] = lambda: SELLER

    response = client.get("/api/reports/marketplace-activity")

    assert response.status_code == 200

def test_food_recovery_report(client):
    app.dependency_overrides[get_current_market_user] = lambda: SELLER

    response = client.get("/api/reports/food-recovery")

    assert response.status_code == 200

def test_inventory_utilization_report(client):
    app.dependency_overrides[get_current_market_user] = lambda: SELLER

    response = client.get("/api/reports/inventory-utilization")

    assert response.status_code == 200

def test_regional_impact_report(client):
    app.dependency_overrides[get_current_market_user] = lambda: SELLER

    response = client.get("/api/reports/regional-impact")

    assert response.status_code == 200

def test_buyer_cannot_view_inventory_utilization(buyer_client):
    app.dependency_overrides[get_current_market_user] = lambda: BUYER

    response = buyer_client.get("/api/reports/inventory-utilization")

    assert response.status_code == 200
    assert response.json() == []

def test_admin_marketplace_activity_report(client):
    app.dependency_overrides[get_current_market_user] = lambda: ADMIN

    response = client.get("/api/reports/marketplace-activity")

    assert response.status_code == 200


def test_admin_food_recovery_report(client):
    app.dependency_overrides[get_current_market_user] = lambda: ADMIN

    response = client.get("/api/reports/food-recovery")

    assert response.status_code == 200

def test_admin_inventory_utilization_report(client):
    app.dependency_overrides[get_current_market_user] = lambda: ADMIN

    response = client.get("/api/reports/inventory-utilization")

    assert response.status_code == 200

def test_admin_regional_impact_report(client):
    app.dependency_overrides[get_current_market_user] = lambda: ADMIN

    response = client.get("/api/reports/regional-impact")

    assert response.status_code == 200

def test_buyer_marketplace_activity_report(buyer_client):
    app.dependency_overrides[get_current_market_user] = lambda: BUYER

    response = buyer_client.get("/api/reports/marketplace-activity")

    assert response.status_code == 200

def test_buyer_food_recovery_report(buyer_client):
    app.dependency_overrides[get_current_market_user] = lambda: BUYER

    response = buyer_client.get("/api/reports/food-recovery")

    assert response.status_code == 200

def test_buyer_regional_impact_report(buyer_client):
    app.dependency_overrides[get_current_market_user] = lambda: BUYER

    response = buyer_client.get("/api/reports/regional-impact")

    assert response.status_code == 200
