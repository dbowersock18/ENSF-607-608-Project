# Product request and response models
from datetime import date, datetime
from typing import Literal
from decimal import Decimal

from pydantic import Field, computed_field, model_validator

from app.core.dates import is_past_best_before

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
    # Where the product is picked up. Included in product lists (GET /api/products and
    # /api/products/mine); None in other responses.
    store_name: str | None = None
    store_city: str | None = None
    store_province: str | None = None

    @computed_field
    @property
    def is_past_best_before(self) -> bool:
        # True from the day after best_before. Buyers never see these products; sellers
        # see them in their own lists, flagged by this field.
        return is_past_best_before(self.best_before)


# ---------------------------------------------------------------------------
# Marketplace catalog (GET /api/products/catalog)
# ---------------------------------------------------------------------------

CatalogSort = Literal[
    "newest", "price_asc", "price_desc", "name_asc", "name_desc", "discount_desc", "rating_desc",
]


class CatalogListing(ApiModel):
    id: int
    title: str


class CatalogStore(ApiModel):
    id: int
    name: str
    city: str
    province: str


class CatalogSeller(ApiModel):
    user_id: int
    name: str


class CatalogRating(ApiModel):
    # Average rating (1-5) of the reviews of the store's orders, or null if it has none yet.
    average: Decimal | None
    count: int


class CatalogProduct(ApiModel):
    id: int
    name: str
    description: str | None
    category: ProductCategory
    unit: str
    price: Decimal
    # From the product's active promotion; 0 if it has none.
    discount_percent: Decimal
    # The price the buyer pays: price minus the discount.
    sale_price: Decimal
    on_sale: bool
    quantity_available: Decimal
    best_before: date | None
    created_at: datetime
    listing: CatalogListing
    store: CatalogStore
    seller: CatalogSeller
    rating: CatalogRating


class CatalogPage(ApiModel):
    items: list[CatalogProduct]
    # Number of products matching the search and filters, across all pages.
    total: int
    page: int
    page_size: int
    total_pages: int
