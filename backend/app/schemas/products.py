# Product request and response models
from datetime import datetime
from typing import Literal

from pydantic import Field, model_validator

from app.schemas.base import ApiModel


ProductCategory = Literal["Vegetables", "Fruit", "Bakery", "Preserves"]


class ProductCreate(ApiModel):
    name: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    category: ProductCategory


class ProductUpdate(ApiModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    category: ProductCategory | None = None
    is_active: bool | None = None

    @model_validator(mode="after")
    def validate_changes(self):
        for field in ("name", "category", "is_active"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        return self


class Product(ApiModel):
    id: int
    seller_user_id: int
    name: str
    description: str | None
    category: ProductCategory
    is_active: bool
    created_at: datetime
