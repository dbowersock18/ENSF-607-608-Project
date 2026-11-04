# Listing request and response models
from datetime import datetime
from pydantic import model_validator
from app.schemas.products import Product, ProductInput

from pydantic import Field

from app.schemas.base import ApiModel


class ListingCreate(ApiModel):
    store_id: int = Field(gt=0)
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    products: list[ProductInput] = Field(min_length=1, max_length=50)

class ListingUpdate(ApiModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    is_active: bool | None = None

    @model_validator(mode="after")
    def validate_changes(self):
        for field in ("title", "is_active"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        return self

class Listing(ApiModel):
    id: int
    store_id: int
    store_name: str
    title: str
    description: str | None
    is_active: bool
    created_at: datetime
    products: list[Product]
