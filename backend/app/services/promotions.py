# Promotion business logic
from app.core.db import engine
from app.repositories import products as products_repo
from app.repositories import promotions as promotions_repo
from app.schemas.promotions import PromotionCreate, PromotionUpdate
from app.services.errors import BadRequestError, ForbiddenError, NotFoundError


def list_promotions(user_id):
    with engine.connect() as connection:
        return promotions_repo.list_promotions(connection, user_id)


def get_promotion(promotion_id, user_id):
    with engine.connect() as connection:
        promotion = promotions_repo.get_promotion(connection, promotion_id)
    if promotion is None:
        raise NotFoundError("Promotion not found")
    if promotion["seller_user_id"] != user_id:
        raise ForbiddenError("You do not own this promotion")
    return promotion


def owned_product(connection, product_id, user_id):
    product = products_repo.get_product(connection, product_id, lock=True)
    if product is None:
        raise NotFoundError("Product not found")
    if product["seller_user_id"] != user_id:
        raise ForbiddenError("You do not own this product")
    return product


def create_promotion(data: PromotionCreate, user_id):
    with engine.begin() as connection:
        owned_product(connection, data.product_id, user_id)
        if promotions_repo.get_product_promotion(connection, data.product_id) is not None:
            raise BadRequestError("Product already has a promotion; update it instead")
        promotion_id = promotions_repo.insert_promotion(connection, data.product_id, data.discount_percent)
        return promotions_repo.get_promotion(connection, promotion_id)


def owned_promotion(connection, promotion_id, user_id):
    promotion = promotions_repo.get_promotion(connection, promotion_id)
    if promotion is None:
        raise NotFoundError("Promotion not found")
    # Use the same product lock as order placement so its price stays consistent.
    owned_product(connection, promotion["product_id"], user_id)
    return promotions_repo.get_promotion(connection, promotion_id, lock=True)


def update_promotion(promotion_id, data: PromotionUpdate, user_id):
    with engine.begin() as connection:
        promotion = owned_promotion(connection, promotion_id, user_id)
        promotion.update(data.model_dump(exclude_unset=True))
        promotions_repo.update_promotion(connection, promotion_id, promotion)
        return promotions_repo.get_promotion(connection, promotion_id)


def deactivate_promotion(promotion_id, user_id):
    with engine.begin() as connection:
        promotion = owned_promotion(connection, promotion_id, user_id)
        promotion["is_active"] = False
        promotions_repo.update_promotion(connection, promotion_id, promotion)
