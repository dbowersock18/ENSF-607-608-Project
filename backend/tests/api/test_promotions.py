
import pytest
from sqlalchemy import text

@pytest.mark.parametrize("discount", ["0", "100"])
def test_create_promotion_rejects_invalid_discount(client, discount):
    response = client.post(
        "/api/promotions",
        json={
            "productId": 1,
            "discountPercent": discount,
        },
    )

    assert response.status_code == 422


def test_create_promotion_rejects_duplicate_promotion(client, db):
    payload = {
        "productId": 1,
        "discountPercent": "20",
    }
    with db.begin() as connection:
        connection.execute(
            text("""
                INSERT INTO inventory (product_id, quantity_available)
                VALUES (1, 10)
            """)
        )
    first_response = client.post("/api/promotions", json=payload)
    second_response = client.post("/api/promotions", json=payload)

    assert first_response.status_code == 201
    assert second_response.status_code == 400


def test_seller_can_deactivate_own_promotion(client, db):
    with db.begin() as connection:
        connection.execute(
            text("""
                INSERT INTO inventory (product_id, quantity_available)
                VALUES (1, 10)
            """)
        )
    response = client.post(
        "/api/promotions",
        json={
            "productId": 1,
            "discountPercent": "20",
        },
    )

    assert response.status_code == 201
    promotion_id = response.json()["id"]

    delete_response = client.delete(
        f"/api/promotions/{promotion_id}"
    )

    assert delete_response.status_code == 204

    with db.connect() as connection:
        is_active = connection.execute(
            text("""
                SELECT is_active
                FROM promotions
                WHERE id = :promotion_id
            """),
            {"promotion_id": promotion_id},
        ).scalar_one()

    assert is_active == 0


def test_seller_cannot_create_promotion_for_another_sellers_product(client, db):
    with db.begin() as connection:
        connection.execute(
            text("""
                INSERT INTO users (id, username, password_hash, role)
                VALUES (3, 'other_seller', 'test_hash', 'seller')
            """)
        )
        connection.execute(
            text("""
                INSERT INTO addresses (
                    id, owner_user_id, street, city, province
                )
                VALUES (2, 3, '123 Test Street', 'Calgary', 'AB')
            """)
        )
        connection.execute(
            text("""
                INSERT INTO sellers (user_id, display_name, address_id)
                VALUES (3, 'Other Seller', 2)
            """)
        )
        connection.execute(
            text("""
                INSERT INTO stores (id, seller_user_id, name, address_id)
                VALUES (2, 3, 'Other Seller Store', 2)
            """)
        )
        connection.execute(
            text("""
                INSERT INTO listings (id, store_id, title)
                VALUES (2, 2, 'Other Seller Listing')
            """)
        )
        connection.execute(
            text("""
                INSERT INTO products (
                    id, listing_id, name, category, price, unit
                )
                VALUES (2, 2, 'Other Tomatoes', 'Vegetables', 6.50, 'kg')
            """)
        )
        connection.execute(
            text("""
                INSERT INTO inventory (product_id, quantity_available)
                VALUES (2, 10)
            """)
        )

    response = client.post(
        "/api/promotions",
        json={"productId": 2, "discountPercent": "20"},
    )

    assert response.status_code == 403


def test_seller_cannot_update_another_sellers_promotion(client, db):
    with db.begin() as connection:
        connection.execute(
            text("""
                INSERT INTO users (id, username, password_hash, role)
                VALUES (3, 'other_seller', 'test_hash', 'seller')
            """)
        )
        connection.execute(
            text("""
                INSERT INTO addresses (
                    id, owner_user_id, street, city, province
                )
                VALUES (2, 3, '123 Test Street', 'Calgary', 'AB')
            """)
        )
        connection.execute(
            text("""
                INSERT INTO sellers (user_id, display_name, address_id)
                VALUES (3, 'Other Seller', 2)
            """)
        )
        connection.execute(
            text("""
                INSERT INTO stores (id, seller_user_id, name, address_id)
                VALUES (2, 3, 'Other Seller Store', 2)
            """)
        )
        connection.execute(
            text("""
                INSERT INTO listings (id, store_id, title)
                VALUES (2, 2, 'Other Seller Listing')
            """)
        )
        connection.execute(
            text("""
                INSERT INTO products (
                    id, listing_id, name, category, price, unit
                )
                VALUES (2, 2, 'Other Tomatoes', 'Vegetables', 6.50, 'kg')
            """)
        )
        connection.execute(
            text("""
                INSERT INTO inventory (product_id, quantity_available)
                VALUES (2, 10)
            """)
        )
        connection.execute(
            text("""
                INSERT INTO promotions (product_id, discount_percent)
                VALUES (2, 20)
            """)
        )

        promotion_id = connection.execute(
            text("""
                SELECT id FROM promotions WHERE product_id = 2
            """)
        ).scalar_one()

    response = client.patch(
        f"/api/promotions/{promotion_id}",
        json={"discountPercent": "30"},
    )

    assert response.status_code == 403
