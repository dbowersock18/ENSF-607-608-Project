# admin request and response models
from datetime import datetime
from typing import Literal
from app.schemas.base import ApiModel


class StatusUpdate(ApiModel):
    is_active: bool


class AdminUser(ApiModel):
    id: int
    username: str
    email: str | None
    role: Literal["buyer", "seller"]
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
