"""API tests for user registration and login.

Run from the backend directory:
    uv run pytest tests/api/test_auth.py -v

These tests use the existing `client` and `db` fixtures in tests/conftest.py.
The `db` fixture must point to a dedicated TEST_DATABASE_URL database.
"""

from sqlalchemy import text

from app.core.db import engine
from app.core.security import verify_password


REGISTER_URL = "/api/auth/register"
LOGIN_URL = "/api/auth/login"
ME_URL = "/api/users/me"


def register_user(
    client,
    *,
    username="test_buyer",
    password="TestPassword123!",
    email="buyer@example.com",
    role="buyer",
):
    return client.post(
        REGISTER_URL,
        json={
            "username": username,
            "password": password,
            "email": email,
            "role": role,
        },
    )


def test_register_buyer_successfully(client, db):
    response = register_user(client)

    assert response.status_code == 201, response.text
    body = response.json()

    assert body["id"] > 0
    assert body["username"] == "test_buyer"
    assert body["email"] == "buyer@example.com"
    assert body["role"] == "buyer"
    assert "password" not in body
    assert "password_hash" not in body

    with engine.connect() as connection:
        user = connection.execute(
            text("""
                SELECT id, username, password_hash, email, role, is_active
                FROM users
                WHERE username = :username
            """),
            {"username": "test_buyer"},
        ).mappings().first()

        buyer_profile = connection.execute(
            text("SELECT user_id FROM buyers WHERE user_id = :user_id"),
            {"user_id": body["id"]},
        ).first()

    assert user is not None
    assert user["email"] == "buyer@example.com"
    assert user["role"] == "buyer"
    assert bool(user["is_active"]) is True
    assert user["password_hash"] != "TestPassword123!"
    assert verify_password("TestPassword123!", user["password_hash"])
    assert buyer_profile is not None


def test_register_seller_creates_seller_profile(client, db):
    response = register_user(
        client,
        username="test_seller_new",
        email="new-seller@example.com",
        role="seller",
    )

    assert response.status_code == 201, response.text
    user_id = response.json()["id"]

    with engine.connect() as connection:
        seller_profile = connection.execute(
            text("SELECT user_id FROM sellers WHERE user_id = :user_id"),
            {"user_id": user_id},
        ).first()
        buyer_profile = connection.execute(
            text("SELECT user_id FROM buyers WHERE user_id = :user_id"),
            {"user_id": user_id},
        ).first()

    assert seller_profile is not None
    assert buyer_profile is None


def test_register_normalizes_username_and_email(client, db):
    response = register_user(
        client,
        username="  MixedCaseBuyer  ",
        email="  MixedCase@example.com  ",
    )

    assert response.status_code == 201, response.text
    assert response.json()["username"] == "mixedcasebuyer"
    assert response.json()["email"] == "mixedcase@example.com"


def test_register_duplicate_username_returns_conflict(client, db):
    first = register_user(client)
    second = register_user(
        client,
        username="test_buyer",
        email="another@example.com",
    )

    assert first.status_code == 201, first.text
    assert second.status_code == 409


def test_register_duplicate_email_returns_conflict(client, db):
    first = register_user(client)
    second = register_user(
        client,
        username="another_buyer",
        email="buyer@example.com",
    )

    assert first.status_code == 201, first.text
    assert second.status_code == 409


def test_register_rejects_short_password(client, db):
    response = register_user(client, password="short")

    assert response.status_code == 422


def test_register_rejects_invalid_email(client, db):
    response = register_user(client, email="not-an-email")

    assert response.status_code == 422


def test_register_rejects_invalid_role(client, db):
    response = register_user(client, role="admin")

    assert response.status_code == 422


def test_register_rejects_unexpected_fields(client, db):
    response = client.post(
        REGISTER_URL,
        json={
            "username": "unexpected_field_user",
            "password": "TestPassword123!",
            "email": "unexpected@example.com",
            "role": "buyer",
            "is_admin": True,
        },
    )

    assert response.status_code == 422


def test_login_with_valid_credentials_returns_token(client, db):
    registration = register_user(client)
    assert registration.status_code == 201, registration.text

    response = client.post(
        LOGIN_URL,
        json={
            "username": "test_buyer",
            "password": "TestPassword123!",
        },
    )

    assert response.status_code == 200, response.text
    body = response.json()

    assert body["access_token"]
    assert body["token_type"] == "bearer"
    assert body["expires_in"] > 0
    assert body["user"]["username"] == "test_buyer"
    assert body["user"]["role"] == "buyer"
    assert "password" not in body["user"]
    assert "password_hash" not in body["user"]


def test_login_token_can_access_current_user_endpoint(client, db):
    registration = register_user(client)
    assert registration.status_code == 201, registration.text

    login_response = client.post(
        LOGIN_URL,
        json={
            "username": "test_buyer",
            "password": "TestPassword123!",
        },
    )
    assert login_response.status_code == 200, login_response.text

    token = login_response.json()["access_token"]
    me_response = client.get(
        ME_URL,
        headers={"Authorization": f"Bearer {token}"},
    )

    assert me_response.status_code == 200, me_response.text
    assert me_response.json()["username"] == "test_buyer"
    assert me_response.json()["role"] == "buyer"


def test_login_rejects_incorrect_password(client, db):
    registration = register_user(client)
    assert registration.status_code == 201, registration.text

    response = client.post(
        LOGIN_URL,
        json={
            "username": "test_buyer",
            "password": "WrongPassword123!",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid username or password"


def test_login_rejects_unknown_username(client, db):
    response = client.post(
        LOGIN_URL,
        json={
            "username": "does_not_exist",
            "password": "TestPassword123!",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid username or password"


def test_login_rejects_inactive_account(client, db):
    registration = register_user(client)
    assert registration.status_code == 201, registration.text
    user_id = registration.json()["id"]

    with engine.begin() as connection:
        connection.execute(
            text("UPDATE users SET is_active = FALSE WHERE id = :user_id"),
            {"user_id": user_id},
        )

    response = client.post(
        LOGIN_URL,
        json={
            "username": "test_buyer",
            "password": "TestPassword123!",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid username or password"


def test_login_rejects_missing_password(client, db):
    response = client.post(
        LOGIN_URL,
        json={"username": "test_buyer"},
    )

    assert response.status_code == 422


def test_login_rejects_missing_username(client, db):
    response = client.post(
        LOGIN_URL,
        json={"password": "TestPassword123!"},
    )

    assert response.status_code == 422


def test_current_user_endpoint_rejects_missing_token(client, db):
    response = client.get(ME_URL)

    assert response.status_code == 401
