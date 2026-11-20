
from decimal import Decimal

from sqlalchemy import text

from app.core.security import get_current_buyer
from app.main import app


def test_buyer_can_save_products_to_cart(buyer_client):
    response = buyer_client.put(
        "/api/cart",
        json={
            "items": [
                {"productId": 1, "quantity": 2},
            ]
        },
    )

    assert response.status_code == 200, response.text
    items = response.json()["items"]

    assert len(items) == 1
    assert items[0]["productId"] == 1
    assert Decimal(str(items[0]["quantity"])) == Decimal("2")


def test_buyer_can_retrieve_saved_cart(buyer_client):
    save_response = buyer_client.put(
        "/api/cart",
        json={
            "items": [
                {"productId": 1, "quantity": 3},
            ]
        },
    )
    assert save_response.status_code == 200, save_response.text

    response = buyer_client.get("/api/cart")

    assert response.status_code == 200
    items = response.json()["items"]

    assert len(items) == 1
    assert items[0]["productId"] == 1
    assert Decimal(str(items[0]["quantity"])) == Decimal("3")


def test_buyer_cannot_save_nonexistent_product_to_cart(buyer_client):
    response = buyer_client.put(
        "/api/cart",
        json={
            "items": [
                {"productId": 999999, "quantity": 2},
            ]
        },
    )

    assert response.status_code == 404


def test_cart_rejects_duplicate_products(buyer_client):
    response = buyer_client.put(
        "/api/cart",
        json={
            "items": [
                {"productId": 1, "quantity": 2},
                {"productId": 1, "quantity": 3},
            ]
        },
    )

    assert response.status_code == 422


def test_buyers_have_separate_carts(buyer_client, db):
    # Buyer 2 saves a product to their cart.
    save_response = buyer_client.put(
        "/api/cart",
        json={
            "items": [
                {"productId": 1, "quantity": 2},
            ]
        },
    )
    assert save_response.status_code == 200, save_response.text

    # Create another buyer.
    with db.begin() as connection:
        connection.execute(
            text("""
                INSERT INTO users
                    (id, username, password_hash, email, role, is_active)
                VALUES
                    (3, 'second_buyer', 'test_password_hash',
                     'second_buyer@example.com', 'buyer', TRUE)
            """)
        )
        connection.execute(
            text("INSERT INTO buyers (user_id) VALUES (3)")
        )

    second_buyer = {
        "id": 3,
        "username": "second_buyer",
        "email": "second_buyer@example.com",
        "role": "buyer",
        "is_active": True,
    }

    # Switch the authenticated buyer to buyer 3.
    app.dependency_overrides[get_current_buyer] = lambda: second_buyer

    second_buyer_response = buyer_client.get("/api/cart")

    assert second_buyer_response.status_code == 200
    assert second_buyer_response.json()["items"] == []

    # Switch back to buyer 2 and confirm their cart remains unchanged.
    app.dependency_overrides[get_current_buyer] = lambda: {
        "id": 2,
        "username": "test_buyer",
        "role": "buyer",
        "is_active": True,
    }

    original_buyer_response = buyer_client.get("/api/cart")

    assert original_buyer_response.status_code == 200
    assert len(original_buyer_response.json()["items"]) == 1
    assert original_buyer_response.json()["items"][0]["productId"] == 1
