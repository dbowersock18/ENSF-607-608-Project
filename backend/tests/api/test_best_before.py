# Best-before rules:
#   - products past their best-before date cannot be seen or ordered by buyers
#   - the worker warns sellers about products close to their date (ProductNearBestBefore)
# Seller is user 1 ("Test Seller", store 1 "Test Farm Store"); buyer is user 2.
# All dates are relative to today, in the market's time zone.
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import text

from app.core.dates import is_past_best_before, market_today
from app.services import products as products_service
from worker.main import process_best_before_alerts

TODAY = market_today()


def days_from_today(days):
    return (TODAY + timedelta(days=days)).isoformat()


def create_products(client, *products):
    # products: (name, quantity, best_before or None)
    response = client.post("/api/listings", json={
        "storeId": 1,
        "title": "Weekend Harvest",
        "products": [
            {"name": name, "category": "Vegetables", "price": "4.00", "unit": "kg",
             "quantity": quantity, "bestBefore": best_before}
            for name, quantity, best_before in products
        ],
    })
    assert response.status_code == 201, response.text
    body = response.json()
    return body["id"], {p["name"]: p["id"] for p in body["products"]}


def set_best_before(db, product_id, best_before):
    # Sellers cannot create products that are already past their date through the API's
    # forms in practice, so tests move the date directly.
    with db.begin() as connection:
        connection.execute(text("UPDATE products SET best_before = :d WHERE id = :id"),
                           {"d": best_before, "id": product_id})


def seller_alerts(db):
    with db.connect() as connection:
        return connection.execute(text("""
            SELECT title, message, link, severity FROM notifications
            WHERE user_id = 1 AND type = 'ProductNearBestBefore' ORDER BY id
        """)).all()


# --- Dates ---------------------------------------------------------------------------

def test_market_today_uses_the_market_time_zone():
    assert TODAY == datetime.now(ZoneInfo("America/Edmonton")).date()


def test_a_product_is_sellable_until_the_end_of_its_best_before_day():
    assert not is_past_best_before(None, TODAY)
    assert not is_past_best_before(TODAY, TODAY)
    assert is_past_best_before(TODAY - timedelta(days=1), TODAY)


# --- Past best-before products are not for sale -----------------------------------------

@pytest.fixture
def products(client, db):
    listing_id, ids = create_products(
        client,
        ("Fresh Carrots", 10, days_from_today(3)),
        ("Last-day Kale", 5, days_from_today(0)),
        ("Old Lettuce", 5, days_from_today(3)),
        ("Potatoes", 20, None),
    )
    set_best_before(db, ids["Old Lettuce"], days_from_today(-1))
    return listing_id, ids


def test_buyers_do_not_see_products_past_their_best_before_date(client, products):
    listing_id, ids = products

    listed = {p["name"] for p in client.get("/api/products").json()}
    in_catalog = {p["name"] for p in client.get("/api/products/catalog").json()["items"]}
    in_listing = {p["name"] for p in client.get(f"/api/listings/{listing_id}").json()["products"]}

    for names in (listed, in_catalog, in_listing):
        assert "Old Lettuce" not in names
        # Still for sale on the best-before day itself, and with no date at all.
        assert {"Fresh Carrots", "Last-day Kale", "Potatoes"} <= names
    assert client.get(f"/api/products/{ids['Old Lettuce']}").status_code == 404


def test_sellers_still_see_their_past_best_before_products_flagged(client, products):
    _, ids = products

    mine = {p["name"]: p for p in client.get("/api/products/mine").json()}

    assert mine["Old Lettuce"]["isPastBestBefore"] is True
    assert mine["Last-day Kale"]["isPastBestBefore"] is False
    assert mine["Potatoes"]["isPastBestBefore"] is False


def test_past_best_before_product_cannot_be_ordered(client, buyer_client, products, bus):
    _, ids = products

    response = buyer_client.post("/api/orders", json={"items": [{"productId": ids["Old Lettuce"], "quantity": 1}]})

    assert response.status_code == 400
    assert response.json()["detail"] == "Old Lettuce is past its best-before date and can no longer be ordered"
    assert "OrderPlaced" not in bus.names()


def test_product_can_be_ordered_on_its_best_before_day(client, buyer_client, products):
    _, ids = products

    response = buyer_client.post("/api/orders", json={"items": [{"productId": ids["Last-day Kale"], "quantity": 1}]})

    assert response.status_code == 202, response.text


# --- Seller alerts --------------------------------------------------------------------

def test_seller_is_warned_about_products_close_to_their_date(client, db, bus):
    _, ids = create_products(
        client,
        ("Carrots", 10, days_from_today(1)),      # tomorrow: warned
        ("Kale", 5, days_from_today(0)),          # today: warned
        ("Pumpkins", 3, days_from_today(3)),      # 3 days away: not yet
        ("Potatoes", 20, None),                   # no date: never
        ("Beets", 0, days_from_today(1)),         # sold out: nothing to promote
    )

    assert process_best_before_alerts(bus) == 2

    events = [e for e in bus.published if e.name == "ProductNearBestBefore"]
    assert {e.payload["product_id"] for e in events} == {ids["Carrots"], ids["Kale"]}
    tomorrow = TODAY + timedelta(days=1)
    alerts = {a.title: a for a in seller_alerts(db)}
    carrots = alerts["Carrots is best before tomorrow"]
    assert carrots.message == (
        f"Hi Test Seller, 10 kg of Carrots at Test Farm Store is best before tomorrow "
        f"({tomorrow:%b} {tomorrow.day}). Create a promotion so it sells before it goes to waste."
    )
    assert carrots.link == "/seller"
    assert carrots.severity == "warning"
    assert "Kale is best before today" in alerts


def test_each_best_before_date_is_warned_about_once(client, db, bus):
    _, ids = create_products(client, ("Carrots", 10, days_from_today(1)))

    process_best_before_alerts(bus)
    assert process_best_before_alerts(bus) == 0  # same date: no second warning
    assert len(seller_alerts(db)) == 1

    # The seller moves the date: that is a new date, so they are warned again.
    client.patch(f"/api/products/{ids['Carrots']}", json={"bestBefore": days_from_today(0)})
    assert process_best_before_alerts(bus) == 1
    assert len(seller_alerts(db)) == 2


def test_alert_suggests_a_bigger_discount_when_already_on_promotion(client, db, bus):
    _, ids = create_products(client, ("Carrots", 10, days_from_today(1)))
    with db.begin() as connection:
        connection.execute(text("INSERT INTO promotions (product_id, discount_percent) VALUES (:id, 25)"),
                           {"id": ids["Carrots"]})

    process_best_before_alerts(bus)

    assert seller_alerts(db)[0].message.endswith(
        "It already has a 25% promotion; a bigger discount could help it sell in time."
    )


def test_alert_delivered_twice_notifies_once(client, db, bus):
    create_products(client, ("Carrots", 10, days_from_today(1)))
    process_best_before_alerts(bus)
    alert = next(e for e in bus.published if e.name == "ProductNearBestBefore")

    bus.publish(alert)  # duplicate delivery

    assert len(seller_alerts(db)) == 1


def test_no_alert_if_the_product_sold_out_before_the_event_was_handled(client, db, bus):
    _, ids = create_products(client, ("Carrots", 10, days_from_today(1)))
    [product] = products_service.list_products_nearing_best_before()
    with db.begin() as connection:
        connection.execute(text("UPDATE inventory SET quantity_available = 0 WHERE product_id = :id"),
                           {"id": ids["Carrots"]})

    products_service.alert_best_before(product, bus)

    assert seller_alerts(db) == []
