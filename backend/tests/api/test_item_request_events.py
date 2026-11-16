# Item request event tests:
#   POST /api/item-requests -> ItemRequestCreated -> sellers are notified
#   POST /api/listings -> ListingCreated -> matching consumer -> ItemRequestMatched -> buyer is notified
# Seller is user 1 (store 1), buyer is user 2; see the fixtures in tests/conftest.py.
from sqlalchemy import text

from app.events.definitions import Event


def create_request(buyer_client, item_name="Tomatoes", max_unit_price=None):
    response = buyer_client.post("/api/item-requests", json={
        "itemName": item_name,
        "quantity": 3,
        "unit": "kg",
        "maxUnitPrice": max_unit_price,
    })
    assert response.status_code == 201, response.text
    return response.json()


def create_listing(client, product_name, price="6.50"):
    response = client.post("/api/listings", json={
        "storeId": 1,
        "title": "Weekend Harvest",
        "products": [{"name": product_name, "category": "Vegetables",
                      "price": price, "unit": "kg", "quantity": 10}],
    })
    assert response.status_code == 201, response.text
    return response.json()


def notifications_for(db, user_id, event_type):
    with db.connect() as connection:
        return connection.execute(
            text("SELECT message FROM notifications WHERE user_id = :id AND type = :type ORDER BY id"),
            {"id": user_id, "type": event_type},
        ).scalars().all()


def test_new_request_publishes_event_and_notifies_sellers(client, buyer_client, db, bus):
    item_request = create_request(buyer_client)

    assert "ItemRequestCreated" in bus.names()
    created = next(e for e in bus.published if e.name == "ItemRequestCreated")
    assert created.payload["request_id"] == item_request["id"]
    # Every active seller is told; the buyer gets a confirmation.
    assert notifications_for(db, 1, "ItemRequestCreated") == [
        "Hi Test Seller, a buyer is looking for 3 kg of Tomatoes. "
        "If you have some to spare, list it and they'll be told."
    ]
    assert notifications_for(db, 2, "ItemRequestCreated") == [
        "Hi test_buyer, your request for 3 kg of Tomatoes was shared with 1 seller. "
        "We'll let you know when a matching listing appears."
    ]


def test_matching_listing_notifies_the_buyer(client, buyer_client, db, bus):
    item_request = create_request(buyer_client, "Tomatoes", max_unit_price="7.00")

    listing = create_listing(client, "Cherry Tomatoes", price="6.50")

    matched = [e for e in bus.published if e.name == "ItemRequestMatched"]
    assert len(matched) == 1
    assert matched[0].payload["request_id"] == item_request["id"]
    assert matched[0].payload["listing_id"] == listing["id"]
    assert notifications_for(db, 2, "ItemRequestMatched") == [
        "Hi test_buyer, Test Farm Store just listed 'Cherry Tomatoes' at $6.50 in "
        "'Weekend Harvest', which may match your request for Tomatoes."
    ]


def test_listing_above_buyers_maximum_price_is_not_matched(client, buyer_client, bus):
    create_request(buyer_client, "Tomatoes", max_unit_price="5.00")

    create_listing(client, "Tomatoes", price="6.50")

    assert "ItemRequestMatched" not in bus.names()


def test_unrelated_listing_is_not_matched(client, buyer_client, bus):
    create_request(buyer_client, "Tomatoes")

    create_listing(client, "Sourdough")

    assert "ItemRequestMatched" not in bus.names()


def test_listing_created_delivered_twice_notifies_buyer_once(client, buyer_client, db, bus):
    create_request(buyer_client, "Tomatoes")
    create_listing(client, "Tomatoes")
    listing_created = next(e for e in bus.published if e.name == "ListingCreated")

    bus.publish(Event.from_json(listing_created.to_json()))  # duplicate delivery

    # The match event has a fixed id, so the duplicate is recognised.
    assert len(notifications_for(db, 2, "ItemRequestMatched")) == 1
    with db.connect() as connection:
        logged = connection.execute(
            text("SELECT COUNT(*) FROM event_log WHERE name = 'ItemRequestMatched'")
        ).scalar()
    assert logged == 1
