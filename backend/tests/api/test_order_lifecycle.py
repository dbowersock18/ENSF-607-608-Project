# Order lifecycle tests: complete or cancel an order -> event -> inventory consumer
# settles the reserved stock -> notification consumer tells the other party.
# Seller is user 1 (store 1), buyer is user 2; see the fixtures in tests/conftest.py.
from sqlalchemy import text

from app.core.security import get_current_user
from app.main import app

SELLER = {"id": 1, "username": "test_seller", "role": "seller", "is_active": True}
OTHER_BUYER = {"id": 3, "username": "someone_else", "role": "buyer", "is_active": True}


def act_as(user):
    # Endpoints that accept any signed-in user (e.g. cancel) use this user.
    app.dependency_overrides[get_current_user] = lambda: user


def reserved_order(client, buyer_client, stock=10, quantity=4):
    # Create a listing and place an order; the in-memory bus reserves it straight away.
    listing = client.post("/api/listings", json={
        "storeId": 1,
        "title": "Fresh Vegetable Listing",
        "products": [{"name": "Tomatoes", "category": "Vegetables",
                      "price": "6.50", "unit": "kg", "quantity": stock}],
    }).json()
    product_id = listing["products"][0]["id"]

    order = buyer_client.post("/api/orders", json={
        "storeId": 1,
        "items": [{"productId": product_id, "quantity": quantity}],
    }).json()
    assert buyer_client.get(f"/api/orders/{order['orderId']}").json()["status"] == "reserved"
    return order["orderId"], product_id


def stock(db, product_id):
    with db.connect() as connection:
        row = connection.execute(
            text("SELECT quantity_available, quantity_reserved FROM inventory WHERE product_id = :id"),
            {"id": product_id},
        ).one()
    return float(row.quantity_available), float(row.quantity_reserved)


def notifications_for(db, user_id):
    with db.connect() as connection:
        return connection.execute(
            text("SELECT type, message FROM notifications WHERE user_id = :id ORDER BY id"),
            {"id": user_id},
        ).all()


def test_reserving_an_order_moves_stock_to_reserved(client, buyer_client, db):
    _, product_id = reserved_order(client, buyer_client, stock=10, quantity=4)

    assert stock(db, product_id) == (6, 4)


def test_order_and_items_are_persisted_and_retrievable(
    client, buyer_client, db
):
    order_id, product_id = reserved_order(
        client, buyer_client, stock=10, quantity=4
    )

    # Verify the order and its item were saved in the database.
    with db.connect() as connection:
        order = connection.execute(
            text("""
                SELECT id, buyer_user_id, store_id, status, total_amount
                FROM orders
                WHERE id = :order_id
            """),
            {"order_id": order_id},
        ).mappings().one()

        item = connection.execute(
            text("""
                SELECT product_id, product_name, quantity, unit_price, unit
                FROM order_items
                WHERE order_id = :order_id
            """),
            {"order_id": order_id},
        ).mappings().one()

    assert order["id"] == order_id
    assert order["buyer_user_id"] == 2
    assert order["store_id"] == 1
    assert order["status"] == "reserved"
    assert item["product_id"] == product_id
    assert item["product_name"] == "Tomatoes"
    assert float(item["quantity"]) == 4
    assert float(item["unit_price"]) == 6.50
    assert item["unit"] == "kg"

    # Verify the saved order can also be retrieved through the API.
    response = buyer_client.get(f"/api/orders/{order_id}")

    assert response.status_code == 200
    assert response.json()["status"] == "reserved"
    assert len(response.json()["items"]) == 1
    assert response.json()["items"][0]["productId"] == product_id


def test_seller_completes_order_and_reserved_stock_is_removed(client, buyer_client, db, bus):
    order_id, product_id = reserved_order(client, buyer_client)

    response = client.post(f"/api/orders/{order_id}/complete")

    assert response.status_code == 200, response.text
    assert response.json()["status"] == "completed"
    assert bus.names()[-1] == "OrderCompleted"
    # The 4 kg was picked up: still 6 available, nothing reserved.
    assert stock(db, product_id) == (6, 0)
    assert notifications_for(db, 2)[-1].message == (
        "Hi test_buyer, thanks for picking up 4 kg Tomatoes from Test Farm Store and buying local!"
    )
    assert notifications_for(db, 1)[-1].type == "OrderCompleted"


def test_buyer_cancels_reserved_order_and_stock_is_returned(client, buyer_client, db, bus):
    order_id, product_id = reserved_order(client, buyer_client)

    response = buyer_client.post(f"/api/orders/{order_id}/cancel")

    assert response.status_code == 200, response.text
    assert response.json()["status"] == "cancelled"
    assert response.json()["statusReason"] == "Cancelled by buyer"
    assert bus.names()[-1] == "OrderCancelled"
    assert stock(db, product_id) == (10, 0)
    # The seller is alerted; the buyer, who cancelled, gets a confirmation.
    assert notifications_for(db, 1)[-1].message == (
        "Hi Test Seller, test_buyer cancelled their order for 4 kg Tomatoes. "
        "Any reserved stock is back on sale."
    )
    assert notifications_for(db, 2)[-1].message == (
        "Hi test_buyer, you cancelled your order for 4 kg Tomatoes from Test Farm Store."
    )


def test_seller_cancels_order_and_buyer_is_notified(client, buyer_client, db):
    order_id, product_id = reserved_order(client, buyer_client)
    act_as(SELLER)

    response = client.post(f"/api/orders/{order_id}/cancel")

    assert response.status_code == 200, response.text
    assert response.json()["statusReason"] == "Cancelled by seller"
    assert stock(db, product_id) == (10, 0)
    assert notifications_for(db, 2)[-1].message == (
        "Hi test_buyer, Test Farm Store cancelled your order for 4 kg Tomatoes."
    )


def test_cancelled_order_cannot_be_completed(client, buyer_client):
    order_id, _ = reserved_order(client, buyer_client)
    buyer_client.post(f"/api/orders/{order_id}/cancel")

    response = client.post(f"/api/orders/{order_id}/complete")

    assert response.status_code == 409


def test_completed_order_cannot_be_cancelled(client, buyer_client, db):
    order_id, product_id = reserved_order(client, buyer_client)
    client.post(f"/api/orders/{order_id}/complete")

    response = buyer_client.post(f"/api/orders/{order_id}/cancel")

    assert response.status_code == 409
    assert stock(db, product_id) == (6, 0)


def test_other_buyer_cannot_cancel_order(client, buyer_client, bus):
    order_id, _ = reserved_order(client, buyer_client)
    act_as(OTHER_BUYER)

    response = buyer_client.post(f"/api/orders/{order_id}/cancel")

    assert response.status_code == 403
    assert "OrderCancelled" not in bus.names()


def test_unknown_order_returns_404(client):
    assert client.post("/api/orders/999/complete").status_code == 404


# --- Regressions from merging the billing, delivery and expiry branches ---------------

def test_completing_an_order_creates_its_receipt(client, buyer_client):
    order_id, _ = reserved_order(client, buyer_client, quantity=4)

    # No receipt until the order is completed.
    assert buyer_client.get(f"/api/orders/{order_id}/receipt").status_code == 409

    client.post(f"/api/orders/{order_id}/complete")
    response = buyer_client.get(f"/api/orders/{order_id}/receipt")

    assert response.status_code == 200, response.text
    receipt = response.json()
    assert receipt["orderId"] == order_id
    assert receipt["totalAmount"] == "26.00"  # 4 kg x 6.50
    # Orders placed without a card are paid at pickup.
    assert receipt["paymentStatus"] == "paid_at_pickup"
    assert receipt["items"][0]["productName"] == "Tomatoes"


def test_expired_orders_can_still_be_listed_and_viewed(client, buyer_client, db, bus):
    from app.services import orders as orders_service

    order_id, _ = reserved_order(client, buyer_client)
    with db.begin() as connection:
        connection.execute(
            text("UPDATE orders SET reservation_expires_at = DATE_SUB(CURRENT_TIMESTAMP, INTERVAL 1 MINUTE) WHERE id = :id"),
            {"id": order_id},
        )
    assert orders_service.expire_order(order_id, bus)

    single = buyer_client.get(f"/api/orders/{order_id}")
    listed = buyer_client.get("/api/orders")

    assert single.status_code == 200, single.text
    assert single.json()["status"] == "expired"
    assert single.json()["delivery"]["status"] == "cancelled"  # the pickup will not happen
    assert listed.status_code == 200, listed.text
