# Generate and verify a password hash.
from pwdlib import PasswordHash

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
