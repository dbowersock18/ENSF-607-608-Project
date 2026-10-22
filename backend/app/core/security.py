# Generate and verify a password hash.
from pwdlib import PasswordHash

from datetime import datetime, timedelta, timezone
import jwt
from app.core.config import settings

# Use the recommended password hasher.
password_hasher = PasswordHash.recommended()

# Use a dummy hash when the username does not exist.
dummy_hash = password_hasher.hash("dummypassword")

# Generate a password hash, return string.
def hash_password(password: str) -> str:
    return password_hasher.hash(password)

# Verify a password hash, return boolean.
def verify_password(password: str, stored_hash: str | None) -> bool:
    return password_hasher.verify(password, stored_hash or dummy_hash)

# Generate a JWT access token for a user, return string.
def create_access_token(user_id: int) -> str:
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)

    # The payload of the JWT token includes the user ID and the expiration time.
    payload = {"sub": str(user_id), "exp": expires_at}

    # Encode the payload using the secret key and the HS256 algorithm, and return the JWT token as a string.
    return jwt.encode(payload, settings.jwt_secret_key.get_secret_value(), algorithm="HS256")
