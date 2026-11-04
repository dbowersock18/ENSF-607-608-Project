# API tests: call an endpoint -> event published -> consumers run -> check the result
# The in-memory bus runs consumers immediately, so results are visible straight away.
# With RabbitMQ, they appear a moment later, once the worker has processed the event.


def create_listing(client, quantity=10):
    response = client.post(
        "/api/listings",
        json={"storeId": 1, "productId": 1, "price": "6.50", "unit": "kg", "quantity": quantity},
    )
    assert response.status_code == 201, response.text #Added response.text to print API validation errors if the test fails
    return response.json()


def test_create_listing_publishes_listing_created(client, bus):
    listing = create_listing(client)

    assert listing["product"] == "Tomatoes"
    assert bus.names() == ["ListingCreated"]
    assert bus.published[0].payload["listing_id"] == listing["id"]


def test_create_listing_rejects_negative_price(client, bus):
    response = client.post(
        "/api/listings",
        json={"storeId": 1, "productId": 1, "price": "-1", "unit": "kg", "quantity": 1},
    )

    assert response.status_code == 422
    assert bus.published == []


def test_place_order_is_accepted_then_reserved(client, bus):
    listing = create_listing(client, quantity=10)

    response = client.post("/api/orders", json={"listingId": listing["id"], "buyerName": "Priya S.", "quantity": 4})

    assert response.status_code == 202
    order = response.json()
    # The response is sent before the consumers run, so it still says "placed".
    assert order["status"] == "placed"
    assert order["buyerName"] == "Priya S."

    # The inventory consumer has since reserved the stock.
    assert client.get(f"/api/orders/{order['orderId']}").json()["status"] == "reserved"
    assert client.get("/api/listings").json()[0]["quantity"] == 6


def test_place_order_without_enough_stock_is_cancelled(client):
    listing = create_listing(client, quantity=2)

    order = client.post("/api/orders", json={"listingId": listing["id"], "buyerName": "Sam", "quantity": 5}).json()

    result = client.get(f"/api/orders/{order['orderId']}").json()
    assert result["status"] == "cancelled"
    assert result["statusReason"] == "Not enough stock"


def test_place_order_for_unknown_listing_returns_404(client, bus):
    response = client.post("/api/orders", json={"listingId": 999, "buyerName": "Sam", "quantity": 1})

    assert response.status_code == 404
    assert bus.published == []


def test_place_order_rejects_zero_quantity(client):
    listing = create_listing(client)

    response = client.post("/api/orders", json={"listingId": listing["id"], "buyerName": "Sam", "quantity": 0})

    assert response.status_code == 422


def test_get_unknown_order_returns_404(client):
    assert client.get("/api/orders/999").status_code == 404


def test_notifications_endpoint_shows_consumer_output(client):
    listing = create_listing(client)
    client.post("/api/orders", json={"listingId": listing["id"], "buyerName": "Priya S.", "quantity": 1})

    notifications = client.get("/api/notifications").json()

    # Newest first, in the same shape as the frontend's Notification type.
    assert [n["type"] for n in notifications] == ["OrderReserved", "OrderPlaced", "ListingCreated"]
    assert set(notifications[0]) == {"notificationId", "type", "message", "timestamp", "severity"}


def test_events_endpoint_lists_every_event(client):
    listing = create_listing(client)
    client.post("/api/orders", json={"listingId": listing["id"], "buyerName": "Priya S.", "quantity": 1})

    events = client.get("/api/events").json()

    assert sorted(e["name"] for e in events) == ["ListingCreated", "OrderPlaced", "OrderReserved"]
    order_placed = next(e for e in events if e["name"] == "OrderPlaced")
    assert order_placed["payload"]["buyer_name"] == "Priya S."
