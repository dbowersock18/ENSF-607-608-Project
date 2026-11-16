from pydantic import Field, model_validator

from app.schemas.base import ApiModel
from app.schemas.orders import OrderItemInput


class ShoppingCart(ApiModel):
    items: list[OrderItemInput] = Field(max_length=50)

    @model_validator(mode="after")
    def validate_items(self):
        product_ids = {item.product_id for item in self.items}
        if len(product_ids) != len(self.items):
            raise ValueError("Each product can appear only once in a cart")
        return self
