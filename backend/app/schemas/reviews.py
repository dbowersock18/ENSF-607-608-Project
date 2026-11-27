# Review request and response models
from datetime import datetime

from pydantic import Field, model_validator

from app.schemas.base import ApiModel


class ReviewCreate(ApiModel):
    # The completed order being reviewed; the store is the order's store.
    order_id: int = Field(gt=0)
    rating: int = Field(ge=1, le=5)
    comment: str | None = Field(default=None, max_length=2000)


class ReviewUpdate(ApiModel):
    rating: int | None = Field(default=None, ge=1, le=5)
    comment: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def validate_changes(self):
        if not self.model_fields_set:
            raise ValueError("Provide at least one field to update")
        if "rating" in self.model_fields_set and self.rating is None:
            raise ValueError("rating cannot be null")
        return self


class Review(ApiModel):
    id: int
    order_id: int
    # Read from the order.
    buyer_user_id: int
    store_id: int
    rating: int
    comment: str | None
    created_at: datetime
    updated_at: datetime
