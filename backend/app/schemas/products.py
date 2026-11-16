# Product request and response models
from datetime import date, datetime
from typing import Literal
from decimal import Decimal

from pydantic import Field, model_validator

from app.schemas.base import ApiModel


ProductCategory = Literal["Vegetables", "Fruit", "Bakery", "Preserves"]


class ProductInput(ApiModel):
    name: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    category: ProductCategory
    price: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    unit: str = Field(min_length=1, max_length=20)
    quantity: Decimal = Field(ge=0, max_digits=10, decimal_places=3)
    best_before: date | None = None

class ProductCreate(ProductInput):
    listing_id: int = Field(gt=0)

class ProductUpdate(ApiModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    category: ProductCategory | None = None
    is_active: bool | None = None
    price: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    unit: str | None = Field(default=None, min_length=1, max_length=20)
    best_before: date | None = None

    @model_validator(mode="after")
    def validate_changes(self):
        for field in ("name", "category", "is_active", "price", "unit"):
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
    listing_id: int
    price: Decimal
    discount_percent: Decimal
    sale_price: Decimal
    unit: str
    quantity_available: Decimal
    quantity_reserved: Decimal
    best_before: date | None
