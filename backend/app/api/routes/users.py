# users
from typing import Literal
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.core.db import engine
from app.core.security import (
    hash_password, create_access_token, verify_password,
    get_current_user,
)
from app.core.config import settings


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
    role: Literal["buyer", "seller"]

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

# Register a new user account, and return the user information.
@router.post("/auth/register", response_model=UserOutput, status_code=201,
             responses={409: {"description": "Username or email is already registered"}},)
def register(data: RegisterInput):
    parameters = {
        "username": data.username,
        "password_hash": hash_password(data.password),
        "email": data.email,
        "role": data.role,
    }

    try:
        with engine.begin() as connection:
            # Execute the SQL statement.
            result = connection.execute(
                text("""
                    INSERT INTO users (username, password_hash, email, role)
                    VALUES (:username, :password_hash, :email, :role)
                """),
                # Pass the parameters for the SQL statement.
                parameters,
            )
            # Get the last inserted row id, which is the user id.
            user_id = result.lastrowid

            if data.role == "seller":
                connection.execute(
                    text("""
                        INSERT INTO sellers (user_id)
                        VALUES (:user_id)
                    """),
                    {"user_id": user_id},
                )
            else:
                connection.execute(
                    text("""
                        INSERT INTO buyers (user_id)
                        VALUES (:user_id)
                    """),
                    {"user_id": user_id},
                )

    except IntegrityError as error:
        # MySQL error 1062 means a duplicate unique value.
        if error.orig.args[0] == 1062:
            raise HTTPException(
                status_code=409,
                detail="Username or email is already registered"
            ) from None # Do not show the original exception in the response for security.

        raise # Raise the original exception if it is not a duplicate error.

    return {
        "id": user_id,
        "username": data.username,
        "email": data.email,
        "role": data.role
    }

# Login an existing user account, and return the access token.
@router.post("/auth/login", response_model=TokenOutput,
             responses={401: {"description": "Invalid username or password"}},)
def login(data: LoginInput):
    with engine.connect() as connection:
        user = connection.execute(
            text("""
                SELECT id, username, email, role, password_hash, is_active
                FROM users
                WHERE username = :username
            """),
            {"username": data.username},
        ).mappings().first() # Get the first row as a dictionary-like object, or None if no rows are returned.

    stored_hash = user["password_hash"] if user is not None else None
    valid_password = verify_password(data.password, stored_hash)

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
        },
    }

# Get the current user from the JWT token in the Authorization header, and return the user information.
@router.get("/users/me", response_model=UserOutput,
    responses={401: {"description": "Invalid or expired token"}},)
def me(user: dict = Depends(get_current_user)):
    return user
