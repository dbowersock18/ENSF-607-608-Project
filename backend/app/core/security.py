# Generate and verify a password hash.
from pwdlib import PasswordHash

from datetime import datetime, timedelta, timezone
import jwt
from jwt.exceptions import InvalidTokenError
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import text

from app.core.config import settings
from app.core.db import engine

# Use the recommended password hasher.
password_hasher = PasswordHash.recommended()

# Use a dummy hash when the username does not exist.
dummy_hash = password_hasher.hash("dummypassword")

# Read the token from the Authorization header.
bearer = HTTPBearer(auto_error=False)

# Generate a password hash, return string.
def hash_password(password: str) -> str:
    return password_hasher.hash(password)

# Verify a password hash, return boolean.
def verify_password(password: str, stored_hash: str | None) -> bool:
    return password_hasher.verify(password, stored_hash or dummy_hash)

# Generate a JWT access token for a user, return string.
def create_access_token(user_id: int) -> str:
    # print("LOGIN SECRET:", settings.jwt_secret_key.get_secret_value())
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)

    # The payload of the JWT token includes the user ID and the expiration time.
    payload = {"sub": str(user_id), "exp": expires_at}

    # Encode the payload using the secret key and the HS256 algorithm, and return the JWT token as a string.
    return jwt.encode(payload, settings.jwt_secret_key.get_secret_value(), algorithm="HS256")

# Raise an HTTPException for authentication errors.
def authentication_error():
    return HTTPException(
        status_code=401,
        detail="Invalid or expired token",
        headers={"WWW-Authenticate": "Bearer"},
    )

# Get the current user from the JWT token in the Authorization header, return a dictionary.
# Use Depends to inject the HTTPAuthorizationCredentials from the Authorization header, and verify the JWT token.
def get_current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)):
    if credentials is None:
        raise authentication_error()

    try:
        # Verify the signature and expiration time.
        payload = jwt.decode(
            credentials.credentials,
            settings.jwt_secret_key.get_secret_value(),
            algorithms=["HS256"],
            options={"require": ["sub", "exp"]},
        )
        user_id = int(payload["sub"])

    except (InvalidTokenError, ValueError, TypeError) as e:
        print("JWT Error", repr(e))
        raise authentication_error()

    with engine.connect() as connection:
        user = connection.execute(
            text("""
                SELECT u.id, u.username, u.email, u.role, u.is_active,
                     (u.role = 'admin') AS is_admin
                FROM users u
                WHERE u.id = :user_id
            """),
            {"user_id": user_id},
        ).mappings().first()

    if user is None or not user["is_active"]:
        raise authentication_error()

    return dict(user)

# Get the current buyer from the current user, return a dictionary.
def get_current_buyer(user: dict = Depends(get_current_user)):
    if user["role"] != "buyer":
        raise HTTPException(
            status_code=403,
            detail="Buyer account required",
        )

    return user

def get_current_seller(user: dict = Depends(get_current_user)):
    print("made it here in get_current_seller")
    if user["role"] != "seller":
        raise HTTPException(
            status_code=403,
            detail="Seller account required",
        )

    return user

def get_current_admin(user: dict = Depends(get_current_user)):
    # Only active users with an admin record can access admin endpoints.
    if user["role"] != "admin":
        raise HTTPException(
            status_code=403,
            detail="Admin permission required",
        )

    return user

def get_current_market_user(user: dict = Depends(get_current_user)):
    # Only buyers and sellers use the regular marketplace endpoints.
    if user["role"] not in ("buyer", "seller"):
        raise HTTPException(
            status_code=403,
            detail="Buyer or seller account required",
        )

    return user
