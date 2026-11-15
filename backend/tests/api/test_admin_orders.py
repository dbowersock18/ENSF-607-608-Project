# Admin order endpoints: list every order (with filters), view one, cancel one.
# Seller is user 1 (store 1 "Test Farm Store"), buyer is user 2; see tests/conftest.py.
import pytest
from sqlalchemy import text

from app.core.security import get_current_admin, get_current_user
from app.main import app

ADMIN = {"id": 99, "username": "admin", "role": "admin", "is_active": True, "is_admin": True}


@pytest.fixture
def admin(buyer_client):
    # Requests from buyer_client are treated as coming from an admin.
    app.dependency_overrides[get_current_admin] = lambda: ADMIN
    return buyer_client


def add_second_store(db):
    with db.begin() as connection:
        connection.execute(text("""
            INSERT INTO addresses (id, owner_user_id, street, city)
            VALUES (2, 1, '2 Market Street', 'Calgary')
        """))
        connection.execute(text("""
            INSERT INTO stores (id, seller_user_id, name, address_id)
            VALUES (2, 1, 'Second Stand', 2)
        """))


def place_order(client, buyer_client, store_id=1, stock=10, quantity=4):
    listing = client.post("/api/listings", json={
        "storeId": store_id,
        "title": "Fresh Vegetable Listing",
        "products": [{"name": "Tomatoes", "category": "Vegetables",
                      "price": "6.50", "unit": "kg", "quantity": stock}],
    }).json()
    product_id = listing["products"][0]["id"]
    order = buyer_client.post("/api/orders", json={
        "items": [{"productId": product_id, "quantity": quantity}],
    }).json()
    return order["orderId"], product_id


def test_admin_lists_every_order_with_store_and_items(client, admin, db):
    add_second_store(db)
    first, _ = place_order(client, admin, store_id=1)
    second, _ = place_order(client, admin, store_id=2)

    response = admin.get("/api/admin/orders")

    assert response.status_code == 200
    orders = response.json()
    assert [o["orderId"] for o in orders] == [second, first]  # newest first
    assert orders[0]["storeName"] == "Second Stand"
    assert orders[0]["sellerUserId"] == 1
    assert orders[1]["items"][0]["productName"] == "Tomatoes"


def test_admin_can_filter_orders(client, admin, db):
    add_second_store(db)
    in_store_1, _ = place_order(client, admin, store_id=1)
    in_store_2, _ = place_order(client, admin, store_id=2)
    rejected, _ = place_order(client, admin, store_id=1, stock=1, quantity=5)

    def ids(query):
        return [o["orderId"] for o in admin.get(f"/api/admin/orders?{query}").json()]

    assert ids("storeId=2") == [in_store_2]
    assert ids("status=cancelled") == [rejected]
    assert ids("status=reserved&storeId=1") == [in_store_1]
    assert ids("buyerUserId=2") == [rejected, in_store_2, in_store_1]
    assert ids("buyerUserId=3") == []


def test_admin_orders_are_paginated(client, admin):
    orders = [place_order(client, admin)[0] for _ in range(3)]

    page = admin.get("/api/admin/orders?limit=2&offset=1").json()

    assert [o["orderId"] for o in page] == [orders[1], orders[0]]


def test_invalid_filters_are_rejected(admin):
    assert admin.get("/api/admin/orders?status=shipped").status_code == 422
    assert admin.get("/api/admin/orders?limit=0").status_code == 422


def test_admin_views_any_order(client, admin):
    order_id, _ = place_order(client, admin)

    response = admin.get(f"/api/admin/orders/{order_id}")

    assert response.status_code == 200
    assert response.json()["status"] == "reserved"
    assert response.json()["storeName"] == "Test Farm Store"
    assert admin.get("/api/admin/orders/999").status_code == 404


def test_admin_cancels_order_and_stock_is_returned(client, admin, db, bus):
    order_id, product_id = place_order(client, admin, stock=10, quantity=4)

    response = admin.post(f"/api/admin/orders/{order_id}/cancel")

    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"
    assert response.json()["statusReason"] == "Cancelled by admin"
    cancelled = [e for e in bus.published if e.name == "OrderCancelled"]
    assert cancelled[0].payload["cancelled_by"] == "admin"
    with db.connect() as connection:
        stock = connection.execute(
            text("SELECT quantity_available, quantity_reserved FROM inventory WHERE product_id = :id"),
            {"id": product_id},
        ).one()
    assert (stock.quantity_available, stock.quantity_reserved) == (10, 0)


def test_admin_cannot_cancel_a_finished_order(client, admin):
    order_id, _ = place_order(client, admin)
    admin.post(f"/api/admin/orders/{order_id}/cancel")

    assert admin.post(f"/api/admin/orders/{order_id}/cancel").status_code == 409
    assert admin.post("/api/admin/orders/999/cancel").status_code == 404


def test_non_admins_get_403(client, buyer_client):
    order_id, _ = place_order(client, buyer_client)
    app.dependency_overrides[get_current_user] = lambda: {
        "id": 2, "username": "test_buyer", "role": "buyer", "is_active": True, "is_admin": False,
    }

    assert buyer_client.get("/api/admin/orders").status_code == 403
    assert buyer_client.get(f"/api/admin/orders/{order_id}").status_code == 403
    assert buyer_client.post(f"/api/admin/orders/{order_id}/cancel").status_code == 403
