# Promotion request and response models
from datetime import datetime
from decimal import Decimal

from pydantic import Field, model_validator

from app.schemas.base import ApiModel


class PromotionCreate(ApiModel):
    product_id: int = Field(gt=0)
    discount_percent: Decimal = Field(gt=0, lt=100, max_digits=5, decimal_places=2)


class PromotionUpdate(ApiModel):
    discount_percent: Decimal | None = Field(default=None, gt=0, lt=100, max_digits=5, decimal_places=2)
    is_active: bool | None = None

    @model_validator(mode="after")
    def validate_changes(self):
        for field in ("discount_percent", "is_active"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        return self


class Promotion(ApiModel):
    id: int
    product_id: int
    seller_user_id: int
    discount_percent: Decimal
    is_active: bool
    created_at: datetime
