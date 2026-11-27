# Mock card payment tests: place an order with a test card -> inventory consumer reserves
# the stock -> payment consumer charges the card -> PaymentSucceeded, or PaymentFailed and
# the stock is released. Seller is user 1 (store 1), buyer is user 2; see tests/conftest.py.
from datetime import date

import pytest
from sqlalchemy import text

from app.api.deps import get_bus
from app.core.security import get_current_user
from app.events.bus import InMemoryEventBus
from app.events.definitions import Event, EventName
from app.main import app
from app.services import payment_gateway
from app.services.errors import BadRequestError

APPROVED = "4242 4242 4242 4242"
DECLINED = "4000 0000 0000 0002"
INSUFFICIENT = "4000 0000 0000 9995"
SELLER = {"id": 1, "username": "test_seller", "role": "seller", "is_active": True}


def card(number=APPROVED, expiry="12/99", cvc="123"):
    return {"method": "card", "cardNumber": number, "expiry": expiry, "cvc": cvc}


def create_product(client, stock=10):
    listing = client.post("/api/listings", json={
        "storeId": 1,
        "title": "Fresh Vegetable Listing",
        "products": [{"name": "Tomatoes", "category": "Vegetables",
                      "price": "6.50", "unit": "kg", "quantity": stock}],
    }).json()
    return listing["products"][0]["id"]


def place(buyer_client, product_id, payment, quantity=4):
    body = {"items": [{"productId": product_id, "quantity": quantity}]}
    if payment is not None:
        body["payment"] = payment
    return buyer_client.post("/api/orders", json=body)


def stock(db, product_id):
    with db.connect() as connection:
        row = connection.execute(
            text("SELECT quantity_available, quantity_reserved FROM inventory WHERE product_id = :id"),
            {"id": product_id},
        ).one()
    return float(row.quantity_available), float(row.quantity_reserved)


def notifications(db, user_id):
    with db.connect() as connection:
        return connection.execute(
            text("SELECT type, title, message FROM notifications WHERE user_id = :id ORDER BY id"),
            {"id": user_id},
        ).all()


def payment_row(db, order_id):
    with db.connect() as connection:
        return connection.execute(
            text("SELECT * FROM payments WHERE order_id = :id"), {"id": order_id},
        ).mappings().one()


# --- Approved and declined cards -----------------------------------------------------

def test_approved_card_is_charged_after_the_stock_is_reserved(client, buyer_client, db, bus):
    product_id = create_product(client)
    response = place(buyer_client, product_id, card(APPROVED))

    assert response.status_code == 202, response.text  # accepted; the outcome follows by event
    order_id = response.json()["orderId"]
    order = buyer_client.get(f"/api/orders/{order_id}").json()
    assert order["status"] == "reserved"
    assert order["payment"] == {"method": "card", "status": "paid", "cardBrand": "Visa",
                                "cardLast4": "4242", "failureReason": None}
    assert stock(db, product_id) == (6, 4)
    assert bus.names() == ["ListingCreated", "OrderPlaced", "OrderReserved", "PaymentSucceeded"]

    # The buyer hears "paid and confirmed" once, not "confirmed" before the charge.
    buyer_types = [n.type for n in notifications(db, 2)]
    assert buyer_types == ["OrderPlaced", "PaymentSucceeded"]
    assert "$26.00 to your Visa ending in 4242" in notifications(db, 2)[-1].message
    assert notifications(db, 1)[-1].type == "PaymentSucceeded"


def test_declined_card_fails_the_order_and_releases_the_stock(client, buyer_client, db, bus):
    product_id = create_product(client)
    order_id = place(buyer_client, product_id, card(DECLINED)).json()["orderId"]

    order = buyer_client.get(f"/api/orders/{order_id}").json()
    assert order["status"] == "payment-failed"
    assert order["statusReason"] == "Payment declined: Your card was declined"
    assert order["payment"]["status"] == "declined"
    assert order["payment"]["failureReason"] == "Your card was declined"
    assert order["delivery"]["status"] == "cancelled"
    # Reserved, then released by the inventory consumer when it handled PaymentFailed.
    assert stock(db, product_id) == (10, 0)
    assert bus.names() == ["ListingCreated", "OrderPlaced", "OrderReserved", "PaymentFailed"]

    buyer_last = notifications(db, 2)[-1]
    assert buyer_last.type == "PaymentFailed"
    assert "Visa ending in 0002 was declined" in buyer_last.message
    seller_last = notifications(db, 1)[-1]
    assert seller_last.type == "PaymentFailed"
    assert "back on sale" in seller_last.message


def test_insufficient_funds_card_is_declined_with_its_reason(client, buyer_client, db):
    product_id = create_product(client)
    order_id = place(buyer_client, product_id, card(INSUFFICIENT)).json()["orderId"]

    order = buyer_client.get(f"/api/orders/{order_id}").json()
    assert order["status"] == "payment-failed"
    assert order["payment"]["failureReason"] == "Insufficient funds"
    assert stock(db, product_id) == (10, 0)


@pytest.mark.parametrize("payment", [None, {"method": "pickup"}])
def test_pay_at_pickup_orders_are_not_charged(client, buyer_client, db, bus, payment):
    product_id = create_product(client)
    order_id = place(buyer_client, product_id, payment).json()["orderId"]

    order = buyer_client.get(f"/api/orders/{order_id}").json()
    assert order["status"] == "reserved"
    assert order["payment"]["method"] == "pickup"
    assert order["payment"]["status"] == "pay_at_pickup"
    assert "PaymentSucceeded" not in bus.names() and "PaymentFailed" not in bus.names()
    # Confirmed straight away, as before payments existed.
    assert [n.type for n in notifications(db, 2)] == ["OrderPlaced", "OrderReserved"]


def test_the_card_number_and_cvc_are_never_stored(client, buyer_client, db):
    product_id = create_product(client)
    order_id = place(buyer_client, product_id, card(APPROVED, cvc="987")).json()["orderId"]

    row = payment_row(db, order_id)
    assert row["card_last4"] == "4242"
    stored = " ".join(str(value) for value in row.values())
    assert "4242424242424242" not in stored
    assert "987" not in stored.replace(row["gateway_token"], "")
    # The token is not shown to anyone either.
    assert "gatewayToken" not in buyer_client.get(f"/api/orders/{order_id}").json()["payment"]


# --- Card details are checked before the order is saved -------------------------------

@pytest.mark.parametrize("payment, message", [
    (card("4242 4242 4242 4241"), "Enter a valid card number"),
    (card("1234"), "Enter a valid card number"),
    ({"method": "card"}, "Enter a valid card number"),
    (card(expiry="01/20"), "This card has expired"),
    (card(expiry="13/30"), "Enter the card expiry date as MM/YY"),
    (card(cvc="12"), "Enter the 3 or 4 digit security code (CVC)"),
])
def test_invalid_card_details_are_rejected_before_the_order_is_saved(
    client, buyer_client, db, bus, payment, message
):
    product_id = create_product(client)
    response = place(buyer_client, product_id, payment)

    assert response.status_code == 400
    assert response.json()["detail"] == message
    # The card number is never repeated back.
    assert "4242" not in response.text
    with db.connect() as connection:
        assert connection.execute(text("SELECT COUNT(*) FROM orders")).scalar() == 0
    assert "OrderPlaced" not in bus.names()


# --- Completion, receipts and refunds ------------------------------------------------

def test_a_card_order_cannot_be_completed_until_it_is_paid(client, buyer_client, db):
    product_id = create_product(client)
    order_id = place(buyer_client, product_id, card(APPROVED)).json()["orderId"]
    # As if the payment consumer had not run yet.
    with db.begin() as connection:
        connection.execute(text("UPDATE payments SET status = 'pending' WHERE order_id = :id"),
                           {"id": order_id})

    response = client.post(f"/api/orders/{order_id}/complete")

    assert response.status_code == 409
    assert response.json()["detail"] == "The card payment for this order has not gone through yet"


def test_receipt_shows_how_the_order_was_paid(client, buyer_client):
    product_id = create_product(client, stock=20)
    card_order = place(buyer_client, product_id, card(APPROVED)).json()["orderId"]
    pickup_order = place(buyer_client, product_id, {"method": "pickup"}).json()["orderId"]
    for order_id in (card_order, pickup_order):
        assert client.post(f"/api/orders/{order_id}/complete").status_code == 200

    by_card = buyer_client.get(f"/api/orders/{card_order}/receipt").json()
    assert by_card["paymentStatus"] == "paid"
    assert by_card["paymentMethod"] == "card"
    assert (by_card["cardBrand"], by_card["cardLast4"]) == ("Visa", "4242")

    at_pickup = buyer_client.get(f"/api/orders/{pickup_order}/receipt").json()
    assert at_pickup["paymentStatus"] == "paid_at_pickup"
    assert at_pickup["cardLast4"] is None


def test_cancelling_a_paid_order_refunds_the_card(client, buyer_client, db):
    product_id = create_product(client)
    order_id = place(buyer_client, product_id, card(APPROVED)).json()["orderId"]

    response = buyer_client.post(f"/api/orders/{order_id}/cancel")

    assert response.status_code == 200, response.text
    assert payment_row(db, order_id)["status"] == "refunded"
    assert stock(db, product_id) == (10, 0)
    assert "will be refunded" in notifications(db, 2)[-1].message


def test_a_seller_cancelling_a_paid_order_also_refunds_it(client, buyer_client, db):
    product_id = create_product(client)
    order_id = place(buyer_client, product_id, card(APPROVED)).json()["orderId"]

    app.dependency_overrides[get_current_user] = lambda: SELLER
    assert client.post(f"/api/orders/{order_id}/cancel").status_code == 200

    assert payment_row(db, order_id)["status"] == "refunded"


def test_a_card_order_rejected_for_lack_of_stock_is_never_charged(client, buyer_client, db, bus):
    product_id = create_product(client, stock=2)
    order_id = place(buyer_client, product_id, card(APPROVED), quantity=4).json()["orderId"]

    order = buyer_client.get(f"/api/orders/{order_id}").json()
    assert order["status"] == "cancelled"
    assert order["payment"]["status"] == "cancelled"
    assert "PaymentSucceeded" not in bus.names()


def test_a_card_order_cancelled_before_it_is_charged_is_not_charged(client, buyer_client, db, bus):
    product_id = create_product(client)
    # As if the buyer cancelled while the order was still waiting for the inventory consumer:
    # take the inventory consumer off the bus so the order stays "placed".
    waiting_bus = InMemoryEventBus([s for s in bus.subscriptions if s.handler.__name__ != "reserve_stock"])
    app.dependency_overrides[get_bus] = lambda: waiting_bus
    order_id = place(buyer_client, product_id, card(APPROVED)).json()["orderId"]

    assert buyer_client.post(f"/api/orders/{order_id}/cancel").status_code == 200

    assert payment_row(db, order_id)["status"] == "cancelled"
    assert "will be refunded" not in notifications(db, 2)[-1].message


# --- Redelivered events ---------------------------------------------------------------

def test_a_redelivered_order_reserved_event_does_not_charge_twice(client, buyer_client, db, bus):
    product_id = create_product(client)
    place(buyer_client, product_id, card(APPROVED))
    reserved = next(e for e in bus.published if e.name == EventName.ORDER_RESERVED)

    bus.publish(reserved)

    assert bus.names().count("PaymentSucceeded") == 1


def test_a_redelivered_payment_failed_event_does_not_release_stock_twice(client, buyer_client, db, bus):
    product_id = create_product(client)
    place(buyer_client, product_id, card(DECLINED))
    failed = next(e for e in bus.published if e.name == EventName.PAYMENT_FAILED)

    bus.publish(Event(event_id=failed.event_id, name=failed.name, payload=failed.payload))

    assert stock(db, product_id) == (10, 0)


# --- Mock gateway ---------------------------------------------------------------------

def test_gateway_recognises_card_brands():
    assert payment_gateway.tokenize(APPROVED, "12/99", "123").brand == "Visa"
    assert payment_gateway.tokenize("5555 5555 5555 4444", "12/99", "123").brand == "Mastercard"
    assert payment_gateway.tokenize("3782 822463 10005", "12/99", "1234").brand == "Amex"


def test_gateway_accepts_a_card_until_the_end_of_its_expiry_month(monkeypatch):
    monkeypatch.setattr(payment_gateway, "market_today", lambda: date(2026, 11, 30))
    assert payment_gateway.tokenize(APPROVED, "11/26", "123").last4 == "4242"
    with pytest.raises(BadRequestError):
        payment_gateway.tokenize(APPROVED, "10/26", "123")


def test_gateway_charges_test_cards_with_the_expected_outcome():
    def outcome(number):
        return payment_gateway.charge(payment_gateway.tokenize(number, "12/99", "123").token, 10)

    assert outcome(APPROVED).approved
    assert outcome(DECLINED) == payment_gateway.ChargeResult(False, "Your card was declined")
    assert outcome(INSUFFICIENT) == payment_gateway.ChargeResult(False, "Insufficient funds")
