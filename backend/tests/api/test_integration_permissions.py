
from sqlalchemy import text

from app.core.security import get_current_seller, get_current_user
from app.main import app


def test_buyer_cannot_create_listing(buyer_client):
    """A buyer must not be allowed to create a seller listing."""

    response = buyer_client.post(
        "/api/listings",
        json={
            "storeId": 1,
            "title": "Buyer Attempted Listing",
            "products": [
                {
                    "name": "Carrots",
                    "category": "Vegetables",
                    "price": "4.50",
                    "unit": "kg",
                    "quantity": 10,
                }
            ],
        },
    )

    assert response.status_code == 403


def test_another_seller_cannot_update_listing(client, db):
    """A seller must not be allowed to update another seller's listing."""

    # Create a second seller, address, profile, and store.
    with db.begin() as connection:
        connection.execute(
            text("""
                INSERT INTO users
                    (id, username, password_hash, email, role, is_active)
                VALUES
                    (3, 'second_seller', 'test_password_hash',
                     'second_seller@example.com', 'seller', TRUE)
            """)
        )

        connection.execute(
            text("""
                INSERT INTO addresses
                    (id, owner_user_id, street, city, province,
                     postal_code, country)
                VALUES
                    (2, 3, '456 Test Street', 'Calgary', 'AB',
                     'T2P 2A2', 'Canada')
            """)
        )

        connection.execute(
            text("""
                INSERT INTO sellers (user_id, display_name, address_id)
                VALUES (3, 'Second Seller', 2)
            """)
        )

        connection.execute(
            text("""
                INSERT INTO stores
                    (id, seller_user_id, name, description,
                     address_id, is_active)
                VALUES
                    (2, 3, 'Second Seller Store',
                     'Store belonging to second seller', 2, TRUE)
            """)
        )

    # Authenticate as the second seller instead of the listing owner.
    second_seller = {
        "id": 3,
        "username": "second_seller",
        "email": "second_seller@example.com",
        "role": "seller",
        "is_active": True,
    }

    app.dependency_overrides[get_current_seller] = lambda: second_seller

    response = client.patch(
        "/api/listings/1",
        json={"title": "Unauthorized Listing Update"},
    )

    assert response.status_code == 403

    # Confirm the original listing was not changed.
    listing_response = client.get("/api/listings/1")
    assert listing_response.status_code == 200
    assert listing_response.json()["title"] == "Test Vegetable Listing"


def test_buyer_cannot_retrieve_another_buyers_order(
    client, buyer_client, db
):
    """A buyer must not be allowed to retrieve another buyer's order."""

    # Create a listing using the existing seller fixture.
    listing_response = client.post(
        "/api/listings",
        json={
            "storeId": 1,
            "title": "Order Privacy Test Listing",
            "products": [
                {
                    "name": "Tomatoes",
                    "category": "Vegetables",
                    "price": "6.50",
                    "unit": "kg",
                    "quantity": 10,
                }
            ],
        },
    )

    assert listing_response.status_code == 201, listing_response.text
    listing = listing_response.json()

    # Place an order as the existing buyer (user ID 2).
    order_response = buyer_client.post(
        "/api/orders",
        json={
            "storeId": listing["storeId"],
            "items": [
                {
                    "productId": listing["products"][0]["id"],
                    "quantity": 2,
                }
            ],
        },
    )

    assert order_response.status_code in (200, 201, 202), order_response.text
    order_id = order_response.json()["orderId"]

    # Create a second buyer (user ID 3).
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
            text("""
                INSERT INTO buyers (user_id)
                VALUES (3)
            """)
        )

    second_buyer = {
        "id": 3,
        "username": "second_buyer",
        "email": "second_buyer@example.com",
        "role": "buyer",
        "is_active": True,
    }

    # Authenticate the order retrieval request as the second buyer.
    app.dependency_overrides[get_current_user] = lambda: second_buyer

    response = buyer_client.get(f"/api/orders/{order_id}")

    assert response.status_code == 403
