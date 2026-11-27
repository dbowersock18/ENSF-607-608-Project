# Review tests: a buyer reviews one of their completed orders, once. The review's store is
# the order's store. Seller is user 1 (store 1), buyer is user 2; see tests/conftest.py.
import pytest
from sqlalchemy import text

from app.core.security import get_current_buyer, get_current_user
from app.main import app

OTHER_BUYER = {"id": 3, "username": "other_buyer", "role": "buyer", "is_active": True}


def create_product(client, stock=20):
    listing = client.post("/api/listings", json={
        "storeId": 1,
        "title": "Fresh Vegetable Listing",
        "products": [{"name": "Tomatoes", "category": "Vegetables",
                      "price": "6.50", "unit": "kg", "quantity": stock}],
    }).json()
    return listing["products"][0]["id"]


def place_order(buyer_client, product_id):
    # The in-memory bus reserves the order straight away.
    order = buyer_client.post("/api/orders", json={"items": [{"productId": product_id, "quantity": 1}]})
    assert order.status_code == 202, order.text
    return order.json()["orderId"]


def completed_order(client, buyer_client, product_id):
    order_id = place_order(buyer_client, product_id)
    assert client.post(f"/api/orders/{order_id}/complete").status_code == 200
    return order_id


def review(buyer_client, order_id, rating=5, comment="Fresh produce and excellent service"):
    return buyer_client.post("/api/reviews", json={"orderId": order_id, "rating": rating, "comment": comment})


def add_other_buyer(db):
    with db.begin() as connection:
        connection.execute(text("""
            INSERT INTO users (id, username, password_hash, role) VALUES (3, 'other_buyer', 'x', 'buyer')
        """))
        connection.execute(text("INSERT INTO buyers (user_id) VALUES (3)"))


def act_as(user):
    app.dependency_overrides[get_current_buyer] = lambda: user
    app.dependency_overrides[get_current_user] = lambda: user


# --- Creating reviews ---------------------------------------------------------------

def test_buyer_can_review_a_completed_order(client, buyer_client):
    order_id = completed_order(client, buyer_client, create_product(client))

    response = review(buyer_client, order_id)

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["orderId"] == order_id
    # The buyer and the store are the order's.
    assert body["buyerUserId"] == 2
    assert body["storeId"] == 1
    assert body["rating"] == 5
    assert body["comment"] == "Fresh produce and excellent service"


def test_each_order_can_be_reviewed_only_once(client, buyer_client):
    order_id = completed_order(client, buyer_client, create_product(client))

    assert review(buyer_client, order_id).status_code == 201
    second = review(buyer_client, order_id, rating=3)

    assert second.status_code == 409
    assert second.json()["detail"] == "You already reviewed this order; update your review instead"


def test_a_buyer_can_review_several_orders_from_the_same_store(client, buyer_client):
    product_id = create_product(client)
    first = completed_order(client, buyer_client, product_id)
    second = completed_order(client, buyer_client, product_id)

    assert review(buyer_client, first, rating=5).status_code == 201
    assert review(buyer_client, second, rating=3).status_code == 201

    store_reviews = buyer_client.get("/api/reviews?storeId=1").json()
    assert sorted(r["orderId"] for r in store_reviews) == [first, second]


@pytest.mark.parametrize("action", ["reserved", "cancelled"])
def test_only_completed_orders_can_be_reviewed(client, buyer_client, action):
    order_id = place_order(buyer_client, create_product(client))
    if action == "cancelled":
        assert buyer_client.post(f"/api/orders/{order_id}/cancel").status_code == 200

    response = review(buyer_client, order_id)

    assert response.status_code == 409
    assert response.json()["detail"] == "Only completed orders can be reviewed"


def test_a_buyer_cannot_review_someone_elses_order(client, buyer_client, db):
    order_id = completed_order(client, buyer_client, create_product(client))
    add_other_buyer(db)
    act_as(OTHER_BUYER)

    response = review(buyer_client, order_id)

    assert response.status_code == 403
    assert response.json()["detail"] == "You can only review your own orders"


def test_reviewing_a_missing_order_returns_404(buyer_client):
    assert review(buyer_client, 999).status_code == 404


@pytest.mark.parametrize("rating", [0, 6])
def test_review_rejects_invalid_rating(client, buyer_client, rating):
    order_id = completed_order(client, buyer_client, create_product(client))

    assert review(buyer_client, order_id, rating=rating).status_code == 422


# --- Reading, editing and deleting ---------------------------------------------------

def test_buyer_lists_their_own_reviews(client, buyer_client):
    order_id = completed_order(client, buyer_client, create_product(client))
    review(buyer_client, order_id, rating=4)

    mine = buyer_client.get("/api/reviews/mine")

    assert mine.status_code == 200
    assert [(r["orderId"], r["rating"]) for r in mine.json()] == [(order_id, 4)]


def test_owner_can_edit_and_delete_their_review(client, buyer_client):
    order_id = completed_order(client, buyer_client, create_product(client))
    review_id = review(buyer_client, order_id).json()["id"]

    updated = buyer_client.patch(f"/api/reviews/{review_id}", json={"rating": 2, "comment": None})
    assert updated.status_code == 200
    assert (updated.json()["rating"], updated.json()["comment"]) == (2, None)

    assert buyer_client.delete(f"/api/reviews/{review_id}").status_code == 204
    assert buyer_client.get(f"/api/reviews/{review_id}").status_code == 404
    # Deleting frees the order to be reviewed again.
    assert review(buyer_client, order_id).status_code == 201


def test_buyer_cannot_update_or_delete_another_buyers_review(client, buyer_client, db):
    order_id = completed_order(client, buyer_client, create_product(client))
    review_id = review(buyer_client, order_id).json()["id"]
    add_other_buyer(db)
    act_as(OTHER_BUYER)

    assert buyer_client.patch(f"/api/reviews/{review_id}", json={"rating": 3}).status_code == 403
    assert buyer_client.delete(f"/api/reviews/{review_id}").status_code == 403


def test_store_rating_comes_from_the_reviews_of_its_orders(client, buyer_client):
    product_id = create_product(client)
    for rating in (5, 4):
        review(buyer_client, completed_order(client, buyer_client, product_id), rating=rating)

    catalog = client.get("/api/products/catalog").json()["items"]
    tomatoes = next(p for p in catalog if p["name"] == "Tomatoes")

    assert tomatoes["rating"] == {"average": "4.5", "count": 2}
