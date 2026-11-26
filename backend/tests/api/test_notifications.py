# Notification tests: personalised messages for every order outcome, item requests
# reaching every seller, read/unread state, and the live push to open browser tabs.
# Seller is user 1 ("Test Seller", store "Test Farm Store"), buyer is user 2 ("test_buyer").
import asyncio
import json
import socket
import threading
import time

import httpx
import pytest
import uvicorn
from sqlalchemy import text

from app.core.security import get_current_user
from app.events.definitions import Event, EventName
from app.events.push import NotificationHub, hub
from app.main import app

SELLER = {"id": 1, "username": "test_seller", "role": "seller", "is_active": True, "is_admin": False}
BUYER = {"id": 2, "username": "test_buyer", "role": "buyer", "is_active": True, "is_admin": False}


def act_as(user):
    app.dependency_overrides[get_current_user] = lambda: user


def place_order(client, buyer_client, stock=10, quantity=4):
    listing = client.post("/api/listings", json={
        "storeId": 1,
        "title": "Fresh Vegetable Listing",
        "products": [{"name": "Tomatoes", "category": "Vegetables",
                      "price": "6.50", "unit": "kg", "quantity": stock}],
    }).json()
    order = buyer_client.post("/api/orders", json={
        "items": [{"productId": listing["products"][0]["id"], "quantity": quantity}],
    }).json()
    return order["orderId"]


def notifications(db, user_id, event_type=None):
    sql = "SELECT type, title, message, link, severity FROM notifications WHERE user_id = :id"
    if event_type:
        sql += " AND type = :type"
    with db.connect() as connection:
        return connection.execute(text(sql + " ORDER BY id"), {"id": user_id, "type": event_type}).all()


# --- Order notifications -------------------------------------------------------------

def test_rejected_order_notifies_buyer_and_seller_with_the_reason(client, buyer_client, db):
    order_id = place_order(client, buyer_client, stock=2, quantity=5)

    [to_buyer] = notifications(db, 2, "OrderRejected")
    [to_seller] = notifications(db, 1, "OrderRejected")
    assert to_buyer.title == f"Order #{order_id} could not be filled"
    assert to_buyer.message == (
        "Hi test_buyer, sorry, Test Farm Store could not fill your order for 5 kg Tomatoes: "
        "not enough stock."
    )
    assert to_buyer.link == "/buyer"
    assert to_seller.link == "/seller"
    assert to_seller.severity == "warning"


def test_every_order_step_notifies_both_parties(client, buyer_client, db):
    order_id = place_order(client, buyer_client)
    client.post(f"/api/orders/{order_id}/complete")

    for user_id in (1, 2):
        assert [n.type for n in notifications(db, user_id)
                if n.type.startswith("Order")] == ["OrderPlaced", "OrderReserved", "OrderCompleted"]


def test_admin_cancellation_notifies_both_parties(client, buyer_client, db):
    order_id = place_order(client, buyer_client)
    act_as({"id": 99, "username": "admin", "role": "admin", "is_active": True, "is_admin": True})

    assert client.post(f"/api/orders/{order_id}/cancel").status_code == 200

    assert "an administrator cancelled your order" in notifications(db, 2, "OrderCancelled")[0].message
    assert "an administrator cancelled test_buyer's order" in notifications(db, 1, "OrderCancelled")[0].message


# --- Item requests reach every seller ------------------------------------------------

def add_seller(db, user_id, name, active=True):
    with db.begin() as connection:
        connection.execute(text("""
            INSERT INTO users (id, username, password_hash, role, is_active)
            VALUES (:id, :username, 'x', 'seller', :active)
        """), {"id": user_id, "username": name.lower().replace(" ", "_"), "active": active})
        connection.execute(text("INSERT INTO sellers (user_id, display_name) VALUES (:id, :name)"),
                           {"id": user_id, "name": name})


def test_item_request_notifies_every_active_seller(client, buyer_client, db):
    add_seller(db, 3, "Prairie Orchard")
    add_seller(db, 4, "Closed Farm", active=False)

    buyer_client.post("/api/item-requests", json={
        "itemName": "Apples", "quantity": 2, "unit": "kg", "maxUnitPrice": "3.50",
    })

    assert notifications(db, 3, "ItemRequestCreated")[0].message == (
        "Hi Prairie Orchard, a buyer is looking for 2 kg of Apples (up to $3.50 per kg). "
        "If you have some to spare, list it and they'll be told."
    )
    assert len(notifications(db, 1, "ItemRequestCreated")) == 1
    assert notifications(db, 4) == []  # inactive seller
    assert "shared with 2 sellers" in notifications(db, 2, "ItemRequestCreated")[0].message


# --- Read / unread -------------------------------------------------------------------

def test_unread_count_and_mark_read(client, buyer_client, db):
    place_order(client, buyer_client)
    act_as(BUYER)

    assert buyer_client.get("/api/notifications/unread-count").json() == {"unreadCount": 2}

    newest = buyer_client.get("/api/notifications").json()[0]
    response = buyer_client.post(f"/api/notifications/{newest['notificationId']}/read")
    assert response.status_code == 200
    assert response.json()["isRead"] is True
    assert buyer_client.get("/api/notifications/unread-count").json() == {"unreadCount": 1}

    assert buyer_client.post("/api/notifications/read-all").json() == {"unreadCount": 0}
    assert buyer_client.get("/api/notifications/unread-count").json() == {"unreadCount": 0}


def test_cannot_mark_someone_elses_notification_read(client, buyer_client, db):
    place_order(client, buyer_client)
    with db.connect() as connection:
        sellers_notification = connection.execute(
            text("SELECT id FROM notifications WHERE user_id = 1 LIMIT 1")
        ).scalar()
    act_as(BUYER)

    assert buyer_client.post(f"/api/notifications/{sellers_notification}/read").status_code == 404


# --- Live push -----------------------------------------------------------------------

def test_each_new_notification_is_announced_once(client, buyer_client, db, bus):
    place_order(client, buyer_client)
    placed = next(e for e in bus.published if e.name == "OrderPlaced")

    def announced_orders():
        return [e for e in bus.published if e.name == "NotificationCreated"
                and e.payload["notification"]["type"].startswith("Order")]

    # OrderPlaced and OrderReserved, each to buyer and seller.
    assert len(announced_orders()) == 4
    assert {e.payload["user_id"] for e in announced_orders()} == {1, 2}
    assert announced_orders()[0].payload["notification"]["title"].startswith("Order #")

    bus.publish(placed)  # duplicate delivery: nothing new saved, nothing announced
    assert len(announced_orders()) == 4


def test_hub_delivers_only_to_the_recipients_streams():
    test_hub = NotificationHub()
    buyer_tab, other_tab = test_hub.connect(2), test_hub.connect(3)

    asyncio.run(test_hub.handle_event(Event(
        name=EventName.NOTIFICATION_CREATED,
        payload={"user_id": 2, "notification": {"id": 7}},
    )))

    assert buyer_tab.get_nowait() == {"id": 7}
    assert other_tab.empty()
    test_hub.disconnect(2, buyer_tab)
    assert 2 not in test_hub.listeners


def test_stream_sends_each_notification_as_a_json_object(stream_server):
    # Reads the real HTTP stream, as the browser does. Regression: the endpoint passed an
    # already-encoded JSON string as `data`, FastAPI encoded it again, and the browser got a
    # quoted string with no fields, so every live pop-up was empty.
    notification = {
        "id": 7, "user_id": 2, "type": "OrderCompleted", "title": "Order #5 complete",
        "message": "Hi test_buyer, thanks for picking up 2 kg Carrots.", "link": "/buyer",
        "severity": "good", "is_read": False, "created_at": "2026-11-14T13:00:00",
    }

    with httpx.stream("GET", f"{stream_server.url}/api/notifications/stream", timeout=10) as response:
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/event-stream")
        lines = response.iter_lines()
        stream_server.push(user_id=2, notification=notification)
        event = read_event(lines)

    assert event["event"] == "notification"
    body = json.loads(event["data"])
    assert isinstance(body, dict)  # an object, not a quoted string
    assert body["notificationId"] == 7
    assert body["title"] == "Order #5 complete"
    assert body["message"] == "Hi test_buyer, thanks for picking up 2 kg Carrots."
    assert body["timestamp"] == "2026-11-14T13:00:00Z"


def read_event(lines):
    # Collect one SSE event ("event:" and "data:" lines up to a blank line), skipping
    # keep-alive comments.
    event = {}
    for line in lines:
        if line.startswith(":"):
            continue
        if not line:
            if event:
                return event
            continue
        field, _, value = line.partition(":")
        event[field] = value.lstrip()
    raise AssertionError("stream ended before an event arrived")


@pytest.fixture
def stream_server():
    # The real app in a local uvicorn server (no lifespan, so no RabbitMQ), with requests
    # treated as coming from the buyer. push() delivers a notification the way the API's
    # RabbitMQ listener does, on the server's own event loop.
    app.dependency_overrides[get_current_user] = lambda: BUYER
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, port=port, lifespan="off", log_level="warning"))
    loop_ready = threading.Event()
    state = {}

    async def serve():
        state["loop"] = asyncio.get_running_loop()
        loop_ready.set()
        await server.serve()

    thread = threading.Thread(target=asyncio.run, args=(serve(),), daemon=True)
    thread.start()
    loop_ready.wait(5)
    for _ in range(100):
        if server.started:
            break
        time.sleep(0.05)

    def push(user_id, notification):
        # Wait for the stream to register, then deliver the notification.
        for _ in range(100):
            if user_id in hub.listeners:
                break
            time.sleep(0.05)
        event = Event(name=EventName.NOTIFICATION_CREATED,
                      payload={"user_id": user_id, "notification": notification})
        asyncio.run_coroutine_threadsafe(hub.handle_event(event), state["loop"]).result(5)

    yield type("StreamServer", (), {"url": f"http://127.0.0.1:{port}", "push": staticmethod(push)})

    hub.close_all()
    hub.closing = False  # the hub is shared by every test
    server.should_exit = True
    thread.join(10)
    app.dependency_overrides.clear()


# --- Every notification has proper text ------------------------------------------------

def test_every_kind_of_notification_has_a_title_and_message(client, buyer_client, db, bus):
    # One scenario that produces every notification type, then checks each saved one.
    from datetime import timedelta

    from app.core.dates import market_today
    from app.services import orders as orders_service
    from worker.main import process_best_before_alerts

    buyer_client.post("/api/item-requests", json={"itemName": "Tomatoes", "quantity": 2, "unit": "kg"})
    completed = place_order(client, buyer_client)                      # ListingCreated, matched, placed, reserved
    client.post(f"/api/orders/{completed}/complete")                   # OrderCompleted
    place_order(client, buyer_client, stock=1, quantity=5)             # OrderRejected
    cancelled = place_order(client, buyer_client)
    buyer_client.post(f"/api/orders/{cancelled}/cancel")               # OrderCancelled
    expired = place_order(client, buyer_client)
    with db.begin() as connection:
        connection.execute(text(
            "UPDATE orders SET reservation_expires_at = DATE_SUB(CURRENT_TIMESTAMP, INTERVAL 1 MINUTE) WHERE id = :id"
        ), {"id": expired})
        connection.execute(text("UPDATE products SET best_before = :d"),
                           {"d": market_today() + timedelta(days=1)})
    orders_service.expire_order(expired, bus)                          # OrderExpired
    process_best_before_alerts(bus)                                    # ProductNearBestBefore

    with db.connect() as connection:
        rows = connection.execute(text("SELECT type, title, message, link FROM notifications")).all()

    assert {row.type for row in rows} == {
        "ListingCreated", "ItemRequestCreated", "ItemRequestMatched",
        "OrderPlaced", "OrderReserved", "OrderRejected", "OrderCompleted",
        "OrderCancelled", "OrderExpired", "ProductNearBestBefore",
    }
    for row in rows:
        for text_value, limit in ((row.title, 120), (row.message, 500)):
            assert text_value.strip(), f"{row.type} notification has empty text"
            assert len(text_value) <= limit
            for leftover in ("None", "{", "}", "$None", "  "):
                assert leftover not in text_value, f"{row.type}: {text_value!r}"
        assert row.link, f"{row.type} notification has no link"
