
# API tests: call an endpoint -> event published -> consumers run -> check the result.
# The in-memory bus runs consumers immediately, so results are visible straight away.
# With RabbitMQ, they appear later, once the worker has processed the event.
from app.core.security import get_current_admin, get_current_user
from app.main import app


def create_listing(client, quantity=10):
    """Create a listing containing one product."""

    response = client.post(
        "/api/listings",
        json={
            "storeId": 1,
            "title": "Fresh Vegetable Listing",
            "description": "Locally grown vegetables",
            "products": [
                {
                    "name": "Tomatoes",
                    "description": "Fresh locally grown tomatoes",
                    "category": "Vegetables",
                    "price": "6.50",
                    "unit": "kg",
                    "quantity": quantity,
                }
            ],
        },
    )

    assert response.status_code == 201, response.text
    return response.json()


def create_order(buyer_client, listing, quantity):
    """Place an order for the product in a listing."""

    product_id = listing["products"][0]["id"]

    return buyer_client.post(
        "/api/orders",
        json={
            "storeId": listing["storeId"],
            "items": [
                {
                    "productId": product_id,
                    "quantity": quantity,
                }
            ],
        },
    )


def get_order_id(order):
    """Support the API's camelCase or snake_case order ID."""

    return order.get("orderId", order.get("order_id"))


def test_create_listing_publishes_listing_created(client, bus):
    listing = create_listing(client)

    assert listing["products"][0]["name"] == "Tomatoes"
    assert bus.names() == ["ListingCreated"]
    assert bus.published[0].payload["listing_id"] == listing["id"]


def test_create_listing_rejects_negative_price(client, bus):
    response = client.post(
        "/api/listings",
        json={
            "storeId": 1,
            "title": "Invalid Listing",
            "products": [
                {
                    "name": "Tomatoes",
                    "category": "Vegetables",
                    "price": "-1",
                    "unit": "kg",
                    "quantity": 1,
                }
            ],
        },
    )

    assert response.status_code == 422
    assert bus.published == []


def test_place_order_is_accepted_then_reserved(client, buyer_client, bus):
    listing = create_listing(client, quantity=10)

    response = create_order(buyer_client, listing, quantity=4)

    assert response.status_code == 202, response.text

    order = response.json()
    order_id = get_order_id(order)

    # The order is initially saved with status "placed".
    assert order["status"] == "placed"
    assert order["buyerName"] == "test_buyer"

    # The inventory consumer subsequently reserves the stock.
    result = buyer_client.get(f"/api/orders/{order_id}")

    assert result.status_code == 200
    assert result.json()["status"] == "reserved"

    # Check the updated product inventory.
    updated_listings = client.get("/api/listings").json()
    updated_product = next(
        product
        for item in updated_listings
        if item["id"] == listing["id"]
        for product in item["products"]
    )

    assert float(updated_product["quantityAvailable"]) == 6


def test_place_order_without_enough_stock_is_cancelled(
    client, buyer_client
):
    listing = create_listing(client, quantity=2)

    response = create_order(buyer_client, listing, quantity=5)

    assert response.status_code == 202, response.text

    order_id = get_order_id(response.json())

    result = buyer_client.get(f"/api/orders/{order_id}")

    assert result.status_code == 200
    assert result.json()["status"] == "cancelled"
    assert result.json()["statusReason"] == "Not enough stock"


def test_place_order_for_unknown_product_returns_404(buyer_client, bus):
    response = buyer_client.post(
        "/api/orders",
        json={
            "storeId": 1,
            "items": [
                {
                    "productId": 999,
                    "quantity": 1,
                }
            ],
        },
    )

    assert response.status_code == 404
    assert bus.published == []


def test_place_order_rejects_zero_quantity(client, buyer_client):
    listing = create_listing(client)

    response = buyer_client.post(
        "/api/orders",
        json={
            "storeId": 1,
            "items": [
                {
                    "productId": listing["products"][0]["id"],
                    "quantity": 0,
                }
            ],
        },
    )

    assert response.status_code == 422


def test_get_unknown_order_returns_404(buyer_client):
    response = buyer_client.get("/api/orders/999")

    assert response.status_code == 404


def test_notifications_endpoint_shows_consumer_output(
    client, buyer_client
):
    listing = create_listing(client)

    response = create_order(buyer_client, listing, quantity=1)
    assert response.status_code == 202, response.text

    notifications_response = buyer_client.get("/api/notifications")

    assert notifications_response.status_code == 200

    notifications = notifications_response.json()

    # Only the buyer's own notifications, newest first. The seller's
    # notifications (e.g. ListingCreated) are not included.
    assert [n["type"] for n in notifications] == [
        "OrderReserved",
        "OrderPlaced",
    ]

    assert set(notifications[0]) == {
        "notificationId",
        "type",
        "title",
        "message",
        "link",
        "severity",
        "isRead",
        "timestamp",
    }
    assert notifications[0]["isRead"] is False
    assert notifications[0]["link"] == "/buyer"
    assert notifications[0]["timestamp"].endswith("Z")  # UTC


def test_events_endpoint_is_admin_only(buyer_client):
    # A real signed-in buyer, as returned by get_current_user.
    app.dependency_overrides[get_current_user] = lambda: {"id": 2, "role": "buyer", "is_admin": False}

    response = buyer_client.get("/api/events")

    assert response.status_code == 403


def test_events_endpoint_lists_every_event(client, buyer_client):
    listing = create_listing(client)

    response = create_order(buyer_client, listing, quantity=1)
    assert response.status_code == 202, response.text

    app.dependency_overrides[get_current_admin] = lambda: {"id": 99, "is_admin": True}
    events_response = buyer_client.get("/api/events")

    assert events_response.status_code == 200

    events = events_response.json()

    business_events = [e["name"] for e in events if e["name"] != "NotificationCreated"]
    assert sorted(business_events) == [
        "ListingCreated",
        "OrderPlaced",
        "OrderReserved",
    ]

    order_placed = next(
        event for event in events
        if event["name"] == "OrderPlaced"
    )

    assert order_placed["payload"]["buyer_name"] == "test_buyer"
