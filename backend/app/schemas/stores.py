# Store request and response models
from datetime import datetime

from pydantic import Field, model_validator

from app.schemas.base import ApiModel


class StoreAddress(ApiModel):
    street: str = Field(min_length=1, max_length=255)
    city: str = Field(min_length=1, max_length=100)
    province: str = Field(default="AB", min_length=1, max_length=20)
    postal_code: str | None = Field(default=None, max_length=10)
    country: str = Field(default="Canada", min_length=1, max_length=20)


class StoreCreate(ApiModel):
    name: str = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=2000)
    address: StoreAddress


class StoreUpdate(ApiModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=2000)
    address: StoreAddress | None = None
    is_active: bool | None = None

    @model_validator(mode="after")
    def validate_changes(self):
        for field in ("name", "address", "is_active"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        return self


class Store(ApiModel):
    id: int
    seller_user_id: int
    name: str
    description: str | None
    address: StoreAddress
    is_active: bool
    created_at: datetime
