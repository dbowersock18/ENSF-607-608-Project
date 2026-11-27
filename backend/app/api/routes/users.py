# users
from typing import Literal
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.core.db import engine
from app.core.security import (
    hash_password, create_access_token, verify_password,
    get_current_user, get_current_buyer, get_current_seller,
)
from app.core.config import settings
from app.repositories import stores as stores_repo
from app.schemas.stores import Store, StoreCreate


router = APIRouter(prefix="/api", tags=["Accounts"])


class UsernameInput(BaseModel):
    # BaseModel from pydantic is a tool for data validation and serialization. 
    # It allows to define the structure of data models, validate input data...
    
    # Reject extra fields in the input data.
    model_config = ConfigDict(extra="forbid")

    username: str = Field(min_length=3, max_length=32)

    # Before validating the username, normalize it to lowercase and strip whitespace.
    @field_validator("username", mode="before")
    @classmethod
    def normalize_username(cls, value):
        if isinstance(value, str):
            return value.strip().lower()

        return value


class RegisterInput(UsernameInput):
    # Password 8-128 characters, no default value.
    # Password not included in the model representation, and JSON schema format is "password".
    password: str = Field(min_length=8, max_length=128, repr=False, 
                          json_schema_extra={"format": "password"})

    # Verify the format of the email, and normalize it to lowercase and strip whitespace.
    # Email is optional, and if not provided, it will be None. 
    email: EmailStr | None = Field(default=None, max_length=254)
    # Verify the role of the user, either "buyer" or "seller". Default is "buyer".
    role: Literal["buyer", "seller"] = "buyer"

    # Before validating the email, normalize it to lowercase and strip whitespace.
    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value):
        if isinstance(value, str):
            return value.strip().lower() or None

        return value

# Output model for user registration, including id, username, email, and role.
class UserOutput(BaseModel):
    id: int
    username: str
    email: EmailStr | None
    role: Literal["buyer", "seller", "admin"]
    is_admin: bool = False


# Input model for updating the current user's email.
class EmailUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr | None = Field(max_length=254)

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value):
        if isinstance(value, str):
            return value.strip().lower() or None

        return value

# Input model for registering a seller together with their first store.
class SellerRegisterInput(RegisterInput):
    # Always a seller; sending "role": "seller" is allowed but not required.
    role: Literal["seller"] = "seller"
    # Shown on the seller profile. Defaults to the store name if not given.
    display_name: str | None = Field(default=None, min_length=1, max_length=100)
    store: StoreCreate

# Output model for seller registration: the new account and its store.
class SellerRegisterOutput(BaseModel):
    user: UserOutput
    store: Store

# Output model for user login.  
class LoginInput(UsernameInput):
    password: str = Field(min_length=1, max_length=128, repr=False,
                          json_schema_extra={"format": "password"})

# Define the output model for the login response, including access token, token type, and expiration time.
class TokenOutput(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserOutput

# Define the input model for address information, including street, city, province, postal code, and country.
class AddressInput(BaseModel):
    # Reject extra fields in the input data, and strip whitespace from string fields.
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True,)

    street: str = Field(min_length=1, max_length=255)
    city: str = Field(min_length=1, max_length=100)
    province: str = Field(default="AB", min_length=1, max_length=20)
    postal_code: str | None = Field(default=None, max_length=10)
    country: str = Field(default="Canada", min_length=1, max_length=20)

class AddressOutput(AddressInput):
    id: int

class BuyerOutput(BaseModel):
    user_id: int
    address: AddressOutput | None

class SellerOutput(BaseModel):
    user_id: int
    display_name: str | None
    address: AddressOutput | None

# Read an address from the database.
def read_address(connection, address_id, user_id):
    if address_id is None:
        return None

    row = connection.execute(
        text("""
            SELECT id, street, city, province, postal_code, country
            FROM addresses
            WHERE id = :address_id
              AND owner_user_id = :user_id
        """),
        {
            "address_id": address_id,
            "user_id": user_id,
        },
    ).mappings().first()

    if row is None:
        raise HTTPException(
            status_code=404,
            detail="Address not found",
        )

    return dict(row)

# Read a buyer profile from the database, including the address.
def read_buyer(user_id):
    with engine.connect() as connection:
        profile = connection.execute(
            text("""
                SELECT address_id
                FROM buyers
                WHERE user_id = :user_id
            """),
            {"user_id": user_id},
        ).mappings().first()

        if profile is None:
            raise HTTPException(
                status_code=404,
                detail="Buyer profile not found",
            )

        address = read_address(connection, profile["address_id"], user_id)

    return {
        "user_id": user_id,
        "address": address,
    }

def read_seller(user_id):
    with engine.connect() as connection:
        profile = connection.execute(
            text("""
                SELECT display_name, address_id
                FROM sellers
                WHERE user_id = :user_id
            """),
            {"user_id": user_id},
        ).mappings().first()

        if profile is None:
            raise HTTPException(
                status_code=404,
                detail="Seller profile not found",
            )

        address = read_address(connection, profile["address_id"], user_id)

    return {
        "user_id": user_id,
        "display_name": profile["display_name"],
        "address": address,
    }

# Model for updating a buyer's information.
class BuyerUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    address: AddressInput

# Model for updating a seller's information.
class SellerUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    display_name: str = Field(min_length=1, max_length=100)
    address: AddressInput

# Save a buyer or seller address to the database.
def save_address(connection, address_id, user_id, address: AddressInput):
    # Convert the AddressInput model to a dictionary of parameters for the SQL statement.
    parameters = address.model_dump()
    parameters["user_id"] = user_id

    if address_id is None:
        # Create an address on the first save.
        result = connection.execute(
            text("""
                INSERT INTO addresses (
                    owner_user_id,
                    street,
                    city,
                    province,
                    postal_code,
                    country
                )
                VALUES (
                    :user_id,
                    :street,
                    :city,
                    :province,
                    :postal_code,
                    :country
                )
            """),
            parameters,
        )

        return result.lastrowid

    # Check ownership before updating an existing address.
    read_address(connection, address_id, user_id)

    # Add the address_id to the parameters for the SQL statement.
    parameters["address_id"] = address_id

    connection.execute(
        text("""
            UPDATE addresses
            SET street = :street,
                city = :city,
                province = :province,
                postal_code = :postal_code,
                country = :country
            WHERE id = :address_id
              AND owner_user_id = :user_id
        """),
        parameters,
    )

    return address_id

# Insert a user and their buyer or seller profile, and return the new user id.
def insert_account(connection, data: RegisterInput, display_name=None):
    result = connection.execute(
        text("""
            INSERT INTO users (username, password_hash, email, role)
            VALUES (:username, :password_hash, :email, :role)
        """),
        {
            "username": data.username,
            "password_hash": hash_password(data.password),
            "email": data.email,
            "role": data.role,
        },
    )
    # Get the last inserted row id, which is the user id.
    user_id = result.lastrowid

    if data.role == "seller":
        connection.execute(
            text("""
                INSERT INTO sellers (user_id, display_name)
                VALUES (:user_id, :display_name)
            """),
            {"user_id": user_id, "display_name": display_name},
        )
    else:
        connection.execute(
            text("""
                INSERT INTO buyers (user_id)
                VALUES (:user_id)
            """),
            {"user_id": user_id},
        )

    return user_id

# Turn a duplicate username or email into a 409 response.
def duplicate_account_error(error: IntegrityError):
    # MySQL error 1062 means a duplicate unique value.
    if error.orig.args[0] == 1062:
        return HTTPException(
            status_code=409,
            detail="Username or email is already registered"
        )
    return None

# Register a new user account, and return the user information.
@router.post("/auth/register", response_model=UserOutput, status_code=201,
             responses={409: {"description": "Username or email is already registered"}},)
def register(data: RegisterInput):
    try:
        with engine.begin() as connection:
            user_id = insert_account(connection, data)

    except IntegrityError as error:
        conflict = duplicate_account_error(error)
        if conflict:
            raise conflict from None # Do not show the original exception in the response for security.

        raise # Raise the original exception if it is not a duplicate error.

    return {
        "id": user_id,
        "username": data.username,
        "email": data.email,
        "role": data.role
    }

# Register a seller and create their first store in one step.
# Everything is saved in one transaction: if any part fails, nothing is created.
@router.post("/auth/register/seller", response_model=SellerRegisterOutput, status_code=201,
             responses={409: {"description": "Username or email is already registered"}},)
def register_seller(data: SellerRegisterInput):
    try:
        with engine.begin() as connection:
            user_id = insert_account(connection, data, data.display_name or data.store.name)

            # The store gets its own address row, separate from the seller's profile address.
            address_id = stores_repo.insert_address(connection, user_id, data.store.address.model_dump())
            store_id = stores_repo.insert_store(
                connection, user_id, data.store.name, data.store.description, address_id
            )
            store = stores_repo.get_store(connection, store_id)

    except IntegrityError as error:
        conflict = duplicate_account_error(error)
        if conflict:
            raise conflict from None

        raise

    return {
        "user": {
            "id": user_id,
            "username": data.username,
            "email": data.email,
            "role": data.role,
        },
        "store": store,
    }

# Login an existing user account, and return the access token.
@router.post("/auth/login", response_model=TokenOutput,
             responses={401: {"description": "Invalid username or password"}},)
def login(data: LoginInput):
    print("login endpoint hit")
    with engine.connect() as connection:
        user = connection.execute(
            text("""
                SELECT u.id, u.username, u.email, u.role, u.password_hash, u.is_active,
                     (u.role = 'admin') AS is_admin
                FROM users u
                WHERE u.username = :username
            """),
            {"username": data.username},
        ).mappings().first() # Get the first row as a dictionary-like object, or None if no rows are returned.

    stored_hash = user["password_hash"] if user is not None else None
    valid_password = verify_password(data.password, stored_hash)
    
    # print('user', user)
    if user is None or not valid_password or not user["is_active"]:
        raise HTTPException(
            status_code=401,
            detail="Invalid username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )# Bearer authentication is used for token-based authentication.

    return {
        "access_token": create_access_token(user["id"]),
        "token_type": "bearer",
        "expires_in": settings.access_token_expire_minutes * 60,
        "user": {
            "id": user["id"],
            "username": user["username"],
            "email": user["email"],
            "role": user["role"],
            "is_admin": bool(user["is_admin"]),
        },
    }

# Get the current user from the JWT token in the Authorization header, and return the user information.
@router.get("/users/me", response_model=UserOutput,
    responses={401: {"description": "Invalid or expired token"}},)
def me(user: dict = Depends(get_current_user)):
    return user


# Update the current user's email address.
@router.patch("/users/me", response_model=UserOutput,
    responses={
        401: {"description": "Invalid or expired token"},
        409: {"description": "Email is already registered"},
    },
)
def update_email(
    data: EmailUpdate,
    user: dict = Depends(get_current_user),
):
    try:
        with engine.begin() as connection:
            connection.execute(
                text("""
                    UPDATE users
                    SET email = :email
                    WHERE id = :user_id
                """),
                {
                    "email": data.email,
                    "user_id": user["id"],
                },
            )

    except IntegrityError as error:
        conflict = duplicate_account_error(error)
        if conflict:
            raise conflict from None

        raise

    return {
        **user,
        "email": data.email,
    }

# Get the current buyer profile from the JWT token in the Authorization header, and return the buyer information.
@router.get("/buyers/me", response_model=BuyerOutput,
    responses={
        401: {"description": "Invalid or expired token"},
        403: {"description": "Buyer account required"},
        404: {"description": "Profile or address not found"},
    },
)
def get_buyer_profile(user: dict = Depends(get_current_buyer)):
    return read_buyer(user["id"])

# Get the current seller profile from the JWT token in the Authorization header, and return the seller information.
@router.get("/sellers/me", response_model=SellerOutput,
    responses={
        401: {"description": "Invalid or expired token"},
        403: {"description": "Seller account required"},
        404: {"description": "Profile or address not found"},
    },
)
def get_seller_profile(user: dict = Depends(get_current_seller)):
    return read_seller(user["id"])

# Update the current buyer profile, including the address.
@router.put("/buyers/me", response_model=BuyerOutput,
    responses={
        401: {"description": "Invalid or expired token"},
        403: {"description": "Buyer account required"},
        404: {"description": "Profile or address not found"},
    },
)
def update_buyer_profile(data: BuyerUpdate, user: dict = Depends(get_current_buyer)):
    with engine.begin() as connection:
        # Update the buyer profile, including the address.
        # For Update: lock the row for the buyer profile to prevent concurrent updates.
        profile = connection.execute(
            text("""
                SELECT address_id
                FROM buyers
                WHERE user_id = :user_id
                FOR UPDATE
            """),
            {"user_id": user["id"]},
        ).mappings().first()

        if profile is None:
            raise HTTPException(
                status_code=404,
                detail="Buyer profile not found",
            )

        address_id = save_address(
            connection,
            profile["address_id"],
            user["id"],
            data.address,
        )
        
        connection.execute(
            text("""
                UPDATE buyers
                SET address_id = :address_id
                WHERE user_id = :user_id
            """),
            {
                "address_id": address_id,
                "user_id": user["id"],
            },
        )

    return read_buyer(user["id"])

# Update the current seller profile, including the display name and address.
@router.put("/sellers/me", response_model=SellerOutput,
    responses={
        401: {"description": "Invalid or expired token"},
        403: {"description": "Seller account required"},
        404: {"description": "Profile or address not found"},
    },
)
def update_seller_profile(data: SellerUpdate, user: dict = Depends(get_current_seller)):
    with engine.begin() as connection:
        profile = connection.execute(
            text("""
                SELECT address_id
                FROM sellers
                WHERE user_id = :user_id
                FOR UPDATE
            """),
            {"user_id": user["id"]},
        ).mappings().first()

        if profile is None:
            raise HTTPException(
                status_code=404,
                detail="Seller profile not found",
            )

        address_id = save_address(
            connection,
            profile["address_id"],
            user["id"],
            data.address,
        )

        connection.execute(
            text("""
                UPDATE sellers
                SET display_name = :display_name,
                    address_id = :address_id
                WHERE user_id = :user_id
            """),
            {
                "display_name": data.display_name,
                "address_id": address_id,
                "user_id": user["id"],
            },
        )

    return read_seller(user["id"])
