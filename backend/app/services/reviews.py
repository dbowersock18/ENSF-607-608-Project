# Review business logic
from sqlalchemy.exc import IntegrityError

from app.core.db import engine
from app.repositories import reviews as reviews_repo
from app.repositories import stores as stores_repo
from app.schemas.reviews import ReviewCreate, ReviewUpdate
from app.services.errors import BadRequestError, ForbiddenError, NotFoundError


def list_reviews(store_id):
    with engine.connect() as connection:
        if stores_repo.get_store(connection, store_id) is None:
            raise NotFoundError("Store not found")
        return reviews_repo.list_reviews(connection, store_id)


def get_review(review_id):
    with engine.connect() as connection:
        review = reviews_repo.get_review(connection, review_id)
    if review is None:
        raise NotFoundError("Review not found")
    return review


def create_review(data: ReviewCreate, user_id):
    try:
        with engine.begin() as connection:
            if not reviews_repo.buyer_exists(connection, user_id):
                raise NotFoundError("Buyer profile not found")
            store = stores_repo.get_store(connection, data.store_id)
            if store is None or not store["is_active"]:
                raise NotFoundError("Store not found")
            review_id = reviews_repo.insert_review(connection, user_id, data.model_dump())
            return reviews_repo.get_review(connection, review_id)
    except IntegrityError as error:
        # The unique constraint also handles simultaneous duplicate submissions.
        if error.orig.args[0] == 1062:
            raise BadRequestError("You already reviewed this store; update your review instead") from None
        raise


def owned_review(connection, review_id, user_id):
    review = reviews_repo.get_review(connection, review_id, lock=True)
    if review is None:
        raise NotFoundError("Review not found")
    if review["buyer_user_id"] != user_id:
        raise ForbiddenError("You do not own this review")
    return review


def update_review(review_id, data: ReviewUpdate, user_id):
    with engine.begin() as connection:
        review = owned_review(connection, review_id, user_id)
        review.update(data.model_dump(exclude_unset=True))
        reviews_repo.update_review(connection, review_id, review)
        return reviews_repo.get_review(connection, review_id)


def delete_review(review_id, user_id):
    with engine.begin() as connection:
        owned_review(connection, review_id, user_id)
        reviews_repo.delete_review(connection, review_id)
