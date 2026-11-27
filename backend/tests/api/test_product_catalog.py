# Marketplace catalog: GET /api/products/catalog
# Seller is user 1 ("Test Seller", store 1 "Test Farm Store" in Calgary); buyer is user 2.
from datetime import timedelta

import pytest
from sqlalchemy import text

from app.core.dates import market_today

URL = "/api/products/catalog"


def create_listing(client, title, products, store_id=1):
    # products: (name, category, price, quantity[, description])
    response = client.post("/api/listings", json={
        "storeId": store_id,
        "title": title,
        "products": [
            {"name": p[0], "category": p[1], "price": p[2], "unit": "kg", "quantity": p[3],
             "description": p[4] if len(p) > 4 else None}
            for p in products
        ],
    })
    assert response.status_code == 201, response.text
    return {p["name"]: p["id"] for p in response.json()["products"]}


@pytest.fixture
def market(client, buyer_client, db):
    # Store 1 (Calgary): four products. Store 2 (Okotoks): two products, one sold out.
    with db.begin() as connection:
        connection.execute(text("""
            INSERT INTO addresses (id, owner_user_id, street, city, province)
            VALUES (2, 1, '2 Orchard Road', 'Okotoks', 'AB')
        """))
        connection.execute(text("""
            INSERT INTO stores (id, seller_user_id, name, address_id)
            VALUES (2, 1, 'Okotoks Orchard', 2)
        """))

    ids = create_listing(client, "Garden Harvest", [
        ("Carrots", "Vegetables", "2.50", 10, "Sweet 100% organic carrots"),
        ("Tomatoes", "Vegetables", "6.00", 5),
        ("Sourdough", "Bakery", "8.00", 3),
        ("Old Kale", "Vegetables", "1.00", 4),
    ])
    ids |= create_listing(client, "Orchard Surplus", [
        ("Apples", "Fruit", "4.00", 20),
        ("Plums", "Fruit", "3.00", 0),  # sold out
    ], store_id=2)

    with db.begin() as connection:
        # 50% off tomatoes: sale price 3.00.
        connection.execute(text("INSERT INTO promotions (product_id, discount_percent) VALUES (:id, 50)"),
                           {"id": ids["Tomatoes"]})
        # An inactive product is never listed.
        connection.execute(text("UPDATE products SET is_active = FALSE WHERE id = :id"),
                           {"id": ids["Old Kale"]})
        # The orchard has a 5-star review (of a completed order); the farm store has none.
        connection.execute(text("""
            INSERT INTO orders (id, buyer_user_id, store_id, buyer_name, total_amount, status)
            VALUES (900, 2, 2, 'test_buyer', 4.00, 'completed')
        """))
        connection.execute(text("INSERT INTO reviews (order_id, rating) VALUES (900, 5)"))
    return ids


def names(client, query=""):
    return [p["name"] for p in client.get(f"{URL}?{query}").json()["items"]]


def test_lists_only_available_products_with_details(client, market):
    response = client.get(f"{URL}?sort=name_asc")

    assert response.status_code == 200
    body = response.json()
    # No sold-out Plums, no inactive Old Kale.
    assert [p["name"] for p in body["items"]] == ["Apples", "Carrots", "Sourdough", "Tomatoes"]
    assert body["total"] == 4

    apples = body["items"][0]
    assert apples["listing"]["title"] == "Orchard Surplus"
    assert apples["store"] == {"id": 2, "name": "Okotoks Orchard", "city": "Okotoks", "province": "AB"}
    assert apples["seller"] == {"userId": 1, "name": "Test Seller"}
    assert apples["rating"] == {"average": "5.0", "count": 1}
    assert apples["quantityAvailable"] == "20.000"


def test_promotion_sets_sale_price_and_on_sale(client, market):
    items = {p["name"]: p for p in client.get(URL).json()["items"]}

    assert items["Tomatoes"]["price"] == "6.00"
    assert items["Tomatoes"]["discountPercent"] == "50.00"
    assert items["Tomatoes"]["salePrice"] == "3.00"
    assert items["Tomatoes"]["onSale"] is True
    assert items["Carrots"]["onSale"] is False
    assert items["Carrots"]["salePrice"] == "2.50"
    assert items["Carrots"]["rating"] == {"average": None, "count": 0}


def test_search_matches_product_listing_and_store(client, market):
    assert names(client, "q=carr") == ["Carrots"]          # product name, any case
    assert names(client, "q=organic") == ["Carrots"]       # description
    assert names(client, "q=orchard") == ["Apples"]        # listing title / store name
    assert names(client, "q=100%25") == ["Carrots"]        # "100%" is matched literally
    assert names(client, "q=%25") == ["Carrots"]
    assert names(client, "q=zucchini") == []


def test_filters(client, market):
    assert set(names(client, "category=Fruit&category=Bakery")) == {"Apples", "Sourdough"}
    assert names(client, "storeId=2") == ["Apples"]
    assert set(names(client, "sellerUserId=1")) == {"Apples", "Carrots", "Sourdough", "Tomatoes"}
    assert names(client, "city=Okotoks") == ["Apples"]
    assert names(client, "onSale=true") == ["Tomatoes"]
    # Price filters use the sale price: Tomatoes cost 3.00 after the promotion.
    assert set(names(client, "minPrice=3&maxPrice=4")) == {"Apples", "Tomatoes"}
    assert names(client, "maxPrice=2.50") == ["Carrots"]


def test_sorting(client, market):
    assert names(client, "sort=price_asc") == ["Carrots", "Tomatoes", "Apples", "Sourdough"]
    assert names(client, "sort=price_desc") == ["Sourdough", "Apples", "Tomatoes", "Carrots"]
    assert names(client, "sort=name_desc") == ["Tomatoes", "Sourdough", "Carrots", "Apples"]
    assert names(client, "sort=discount_desc")[0] == "Tomatoes"
    assert names(client, "sort=rating_desc")[0] == "Apples"  # only reviewed store first
    # Default is newest first: the orchard listing was created last.
    assert names(client)[0] == "Apples"


def test_pagination(client, market):
    first = client.get(f"{URL}?sort=name_asc&pageSize=3").json()
    second = client.get(f"{URL}?sort=name_asc&pageSize=3&page=2").json()
    beyond = client.get(f"{URL}?sort=name_asc&pageSize=3&page=3").json()

    assert [p["name"] for p in first["items"]] == ["Apples", "Carrots", "Sourdough"]
    assert [p["name"] for p in second["items"]] == ["Tomatoes"]
    assert (first["total"], first["page"], first["pageSize"], first["totalPages"]) == (4, 1, 3, 2)
    assert beyond["items"] == [] and beyond["total"] == 4


@pytest.mark.parametrize("query", [
    "minPrice=5&maxPrice=1",
    "pageSize=101",
    "page=0",
    "sort=cheapest",
    "category=Meat",
    "minPrice=-1",
])
def test_invalid_parameters_return_422(client, query):
    assert client.get(f"{URL}?{query}").status_code == 422


def test_empty_marketplace(client):
    body = client.get(URL).json()

    assert body == {"items": [], "total": 0, "page": 1, "pageSize": 20, "totalPages": 0}


def test_checkout_charges_the_promotion_price(client, buyer_client, market):
    # Restored promotion pricing: what the catalog shows is what the buyer pays.
    response = buyer_client.post("/api/orders", json={
        "items": [{"productId": market["Tomatoes"], "quantity": 2}],
    })

    assert response.status_code == 202, response.text
    assert response.json()["totalAmount"] == "6.00"  # 2 kg x 3.00
    assert response.json()["items"][0]["unitPrice"] == "3.00"


def test_best_before_is_returned_and_editable(client, market):
    # Regression: the merge dropped best_before from the shared product query, which
    # broke every product response and PATCH /api/products/{id}.
    # The date is relative to today, so the product never becomes past its best-before date.
    product_id = market["Carrots"]
    best_before = (market_today() + timedelta(days=5)).isoformat()

    response = client.patch(f"/api/products/{product_id}", json={"bestBefore": best_before})

    assert response.status_code == 200, response.text
    assert response.json()["bestBefore"] == best_before
    assert client.get(f"/api/products/{product_id}").json()["bestBefore"] == best_before
    carrots = next(p for p in client.get(URL).json()["items"] if p["name"] == "Carrots")
    assert carrots["bestBefore"] == best_before


def test_product_list_includes_the_pickup_location(client, market):
    # The marketplace filters and sorts by location using these fields.
    products = {p["name"]: p for p in client.get("/api/products").json()}

    assert products["Carrots"]["storeName"] == "Test Farm Store"
    assert (products["Carrots"]["storeCity"], products["Carrots"]["storeProvince"]) == ("Calgary", "AB")
    assert products["Apples"]["storeName"] == "Okotoks Orchard"
    assert products["Apples"]["storeCity"] == "Okotoks"
    # Sellers see the same fields on their own products.
    mine = client.get("/api/products/mine").json()
    assert {p["storeCity"] for p in mine} == {"Calgary", "Okotoks"}
