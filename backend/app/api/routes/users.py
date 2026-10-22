# users
from typing import Literal
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.core.db import engine
from app.core.security import hash_password


router = APIRouter(prefix="/api", tags=["Accounts"])


class UsernameInput(BaseModel):
    # BaseModel from pydantic is a tool for data validation and serialization. 
    # It allows to define the structure of data models, validate input data...
    
    # Ignore extra fields in the input data, such as "role".
    model_config = ConfigDict(extra="ignore")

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
