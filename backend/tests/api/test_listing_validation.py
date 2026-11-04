# Tests for listing validation.
# These tests assume your ListingCreate schema rejects zero and negative prices and non-positive quantities. 
# If the tests fail, we will inspect the schema and decide whether the implementation or the expected result needs correcting.

def test_listing_rejects_negative_price(client, bus):
    response = client.post(
        "/api/listings",
        json={
            "product": "Tomatoes",
            "price": "-2.00",
            "unit": "kg",
            "quantity": 10,
        },
    )

    assert response.status_code == 422
    assert bus.names() == []


def test_listing_rejects_zero_price(client, bus):
    response = client.post(
        "/api/listings",
        json={
            "product": "Tomatoes",
            "price": "0.00",
            "unit": "kg",
            "quantity": 10,
        },
    )

    assert response.status_code == 422
    assert bus.names() == []


def test_listing_rejects_zero_quantity(client, bus):
    response = client.post(
        "/api/listings",
        json={
            "product": "Tomatoes",
            "price": "6.50",
            "unit": "kg",
            "quantity": 0,
        },
    )

    assert response.status_code == 422
    assert bus.names() == []