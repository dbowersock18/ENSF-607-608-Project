# admin request and response models
from datetime import datetime
from typing import Literal
from app.schemas.base import ApiModel
from pydantic import ConfigDict, EmailStr, Field, field_validator


class StatusUpdate(ApiModel):
    is_active: bool


class AdminUser(ApiModel):
    id: int
    username: str
    email: str | None
    role: Literal["buyer", "seller", "admin"]
    is_active: bool
    is_admin: bool
    created_at: datetime


class AdminListing(ApiModel):
    id: int
    store_id: int
    store_name: str
    seller_user_id: int
    title: str
    is_active: bool
    created_at: datetime

class AdminCreate(ApiModel):
    model_config = ConfigDict(extra="forbid")

    username: str = Field(min_length=3, max_length=32)
    password: str = Field(min_length=8, max_length=128, repr=False, json_schema_extra={"format": "password"})
    email: EmailStr | None = Field(default=None, max_length=254)

    @field_validator("username", mode="before")
    @classmethod
    def normalize_username(cls, value):
        if isinstance(value, str):
            return value.strip().lower()

        return value

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value):
        if isinstance(value, str):
            return value.strip().lower() or None

        return value
