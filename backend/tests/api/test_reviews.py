
import pytest


def test_buyer_can_submit_review(buyer_client):
    response = buyer_client.post(
        "/api/reviews",
        json={
            "storeId": 1,
            "rating": 5,
            "comment": "Fresh produce and excellent service",
        },
    )

    assert response.status_code == 201, response.text
    review = response.json()
    assert review["buyerUserId"] == 2
    assert review["storeId"] == 1
    assert review["rating"] == 5
    assert review["comment"] == "Fresh produce and excellent service"


def test_buyer_cannot_submit_duplicate_store_review(buyer_client):
    payload = {
        "storeId": 1,
        "rating": 4,
        "comment": "Good produce",
    }

    first_response = buyer_client.post("/api/reviews", json=payload)
    second_response = buyer_client.post("/api/reviews", json=payload)

    assert first_response.status_code == 201
    assert second_response.status_code == 400


@pytest.mark.parametrize("rating", [0, 6])
def test_review_rejects_invalid_rating(buyer_client, rating):
    response = buyer_client.post(
        "/api/reviews",
        json={"storeId": 1, "rating": rating},
    )

    assert response.status_code == 422


def test_buyer_cannot_update_or_delete_another_buyers_review(
    buyer_client, db
):
    from sqlalchemy import text

    with db.begin() as connection:
        connection.execute(
            text("""
                INSERT INTO users (id, username, password_hash, role)
                VALUES (3, 'other_buyer', 'test_hash', 'buyer')
            """)
        )
        connection.execute(
            text("""
                INSERT INTO buyers (user_id)
                VALUES (3)
            """)
        )
        connection.execute(
            text("""
                INSERT INTO reviews (buyer_user_id, store_id, rating, comment)
                VALUES (3, 1, 5, 'Another buyer review')
            """)
        )
        review_id = connection.execute(
            text("""
                SELECT id FROM reviews
                WHERE buyer_user_id = 3 AND store_id = 1
            """)
        ).scalar_one()

    update_response = buyer_client.patch(
        f"/api/reviews/{review_id}",
        json={"rating": 3},
    )
    delete_response = buyer_client.delete(
        f"/api/reviews/{review_id}"
    )

    assert update_response.status_code == 403
    assert delete_response.status_code == 403