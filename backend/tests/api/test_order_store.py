# Order store tests: the store is worked out from the products, so storeId is optional.
# Seller is user 1 (store 1), buyer is user 2; see the fixtures in tests/conftest.py.
from sqlalchemy import text


def create_product(client, name="Tomatoes", store_id=1):
    listing = client.post("/api/listings", json={
        "storeId": store_id,
        "title": f"{name} Listing",
        "products": [{"name": name, "category": "Vegetables",
                      "price": "6.50", "unit": "kg", "quantity": 10}],
    })
    assert listing.status_code == 201, listing.text
    return listing.json()["products"][0]["id"]


def add_second_store(db):
    # A second store for seller 1, with its own pickup address.
    with db.begin() as connection:
        connection.execute(text("""
            INSERT INTO addresses (id, owner_user_id, street, city)
            VALUES (2, 1, '2 Market Street', 'Calgary')
        """))
        connection.execute(text("""
            INSERT INTO stores (id, seller_user_id, name, address_id)
            VALUES (2, 1, 'Second Stand', 2)
        """))


def test_order_without_store_id_uses_the_products_store(client, buyer_client):
    product_id = create_product(client)

    response = buyer_client.post("/api/orders", json={
        "items": [{"productId": product_id, "quantity": 1}],
    })

    assert response.status_code == 202, response.text
    assert response.json()["storeId"] == 1


def test_order_with_matching_store_id_is_accepted(client, buyer_client):
    product_id = create_product(client)

    response = buyer_client.post("/api/orders", json={
        "storeId": 1,
        "items": [{"productId": product_id, "quantity": 1}],
    })

    assert response.status_code == 202, response.text


def test_order_with_wrong_store_id_returns_400(client, buyer_client, db, bus):
    add_second_store(db)
    product_id = create_product(client)

    response = buyer_client.post("/api/orders", json={
        "storeId": 2,
        "items": [{"productId": product_id, "quantity": 1}],
    })

    assert response.status_code == 400
    assert response.json()["detail"] == "The products do not belong to store 2"
    assert "OrderPlaced" not in bus.names()


def test_order_with_items_from_two_stores_returns_400(client, buyer_client, db, bus):
    add_second_store(db)
    first = create_product(client, "Tomatoes", store_id=1)
    second = create_product(client, "Carrots", store_id=2)

    response = buyer_client.post("/api/orders", json={
        "items": [{"productId": first, "quantity": 1}, {"productId": second, "quantity": 1}],
    })

    assert response.status_code == 400
    assert response.json()["detail"] == "All items in an order must come from the same store"
    assert "OrderPlaced" not in bus.names()
