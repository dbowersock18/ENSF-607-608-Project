# Item request input and response models
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import ConfigDict, Field, model_validator

from app.schemas.base import ApiModel


class ItemRequestCreate(ApiModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    item_name: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    quantity: Decimal = Field(gt=0, max_digits=10, decimal_places=3)
    unit: str = Field(min_length=1, max_length=20)
    max_unit_price: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)


class ItemRequestUpdate(ApiModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    item_name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    quantity: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=3)
    unit: str | None = Field(default=None, min_length=1, max_length=20)
    max_unit_price: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    status: Literal["open", "fulfilled"] | None = None

    @model_validator(mode="after")
    def validate_changes(self):
        if not self.model_fields_set:
            raise ValueError("Provide at least one field to update")
        for field in ("item_name", "quantity", "unit", "status"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        return self


class ItemRequest(ApiModel):
    id: int
    buyer_user_id: int
    item_name: str
    description: str | None
    quantity: float
    unit: str
    max_unit_price: float | None
    status: Literal["open", "fulfilled", "cancelled"]
    created_at: datetime
    updated_at: datetime
