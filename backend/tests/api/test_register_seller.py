"""API tests for registering a seller together with their first store.

Run from the backend directory:
    uv run pytest tests/api/test_register_seller.py -v
"""

from sqlalchemy import text

from app.core.security import verify_password


REGISTER_SELLER_URL = "/api/auth/register/seller"
LOGIN_URL = "/api/auth/login"


def seller_data(username="green_acres", email="farm@example.com", **overrides):
    data = {
        "username": username,
        "password": "TestPassword123!",
        "email": email,
        "display_name": "Green Acres Farm",
        "store": {
            "name": "Green Acres Farm Stand",
            "description": "Vegetables picked this week.",
            "address": {
                "street": "1 Farm Road",
                "city": "Calgary",
                "postalCode": "T2X 1A1",
            },
        },
    }
    data.update(overrides)
    return data


def count(db, sql, **params):
    with db.connect() as connection:
        return connection.execute(text(sql), params).scalar()


def test_register_seller_creates_user_seller_and_store(client, db):
    response = client.post(REGISTER_SELLER_URL, json=seller_data())

    assert response.status_code == 201, response.text
    body = response.json()
    user_id = body["user"]["id"]

    assert body["user"]["username"] == "green_acres"
    assert body["user"]["role"] == "seller"
    assert body["store"]["sellerUserId"] == user_id
    assert body["store"]["name"] == "Green Acres Farm Stand"
    assert body["store"]["address"]["city"] == "Calgary"
    assert body["store"]["address"]["province"] == "AB"  # default
    assert body["store"]["isActive"] is True

    with db.connect() as connection:
        user = connection.execute(
            text("SELECT role, password_hash FROM users WHERE id = :id"), {"id": user_id}
        ).one()
        seller = connection.execute(
            text("SELECT display_name FROM sellers WHERE user_id = :id"), {"id": user_id}
        ).one()

    assert user.role == "seller"
    assert verify_password("TestPassword123!", user.password_hash)
    assert seller.display_name == "Green Acres Farm"


def test_new_store_is_listed_publicly(client):
    store_id = client.post(REGISTER_SELLER_URL, json=seller_data()).json()["store"]["id"]

    response = client.get(f"/api/stores/{store_id}")

    assert response.status_code == 200
    assert response.json()["name"] == "Green Acres Farm Stand"


def test_display_name_defaults_to_store_name(client, db):
    data = seller_data()
    del data["display_name"]

    user_id = client.post(REGISTER_SELLER_URL, json=data).json()["user"]["id"]

    assert count(db, "SELECT display_name FROM sellers WHERE user_id = :id", id=user_id) == "Green Acres Farm Stand"


def test_registered_seller_can_log_in(client):
    client.post(REGISTER_SELLER_URL, json=seller_data())

    response = client.post(LOGIN_URL, json={"username": "green_acres", "password": "TestPassword123!"})

    assert response.status_code == 200, response.text
    assert response.json()["user"]["role"] == "seller"


def test_duplicate_username_returns_409_and_creates_nothing(client, db):
    client.post(REGISTER_SELLER_URL, json=seller_data())
    stores_before = count(db, "SELECT COUNT(*) FROM stores")
    addresses_before = count(db, "SELECT COUNT(*) FROM addresses")

    response = client.post(REGISTER_SELLER_URL, json=seller_data(email="other@example.com"))

    assert response.status_code == 409
    # The transaction was rolled back: no extra store or address.
    assert count(db, "SELECT COUNT(*) FROM stores") == stores_before
    assert count(db, "SELECT COUNT(*) FROM addresses") == addresses_before


def test_missing_store_returns_422(client, db):
    data = seller_data()
    del data["store"]

    response = client.post(REGISTER_SELLER_URL, json=data)

    assert response.status_code == 422
    assert count(db, "SELECT COUNT(*) FROM users WHERE username = 'green_acres'") == 0


def test_buyer_role_is_rejected(client):
    response = client.post(REGISTER_SELLER_URL, json=seller_data(role="buyer"))

    assert response.status_code == 422


def test_store_without_address_street_returns_422(client):
    data = seller_data()
    data["store"]["address"]["street"] = ""

    response = client.post(REGISTER_SELLER_URL, json=data)

    assert response.status_code == 422
