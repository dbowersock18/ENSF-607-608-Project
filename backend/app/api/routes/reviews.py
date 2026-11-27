# Review endpoints
from fastapi import APIRouter, Depends, HTTPException, Query, Response

from app.core.security import get_current_buyer
from app.schemas.reviews import Review, ReviewCreate, ReviewUpdate
from app.services import reviews as reviews_service
from app.services.errors import ConflictError, ForbiddenError, NotFoundError


router = APIRouter(prefix="/api/reviews", tags=["Reviews"])


@router.get("", response_model=list[Review])
def list_reviews(store_id: int = Query(alias="storeId", gt=0)):
    try:
        return reviews_service.list_reviews(store_id)
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from None


@router.get("/mine", response_model=list[Review])
def list_my_reviews(user: dict = Depends(get_current_buyer)):
    # The signed-in buyer's reviews, one per reviewed order.
    return reviews_service.list_my_reviews(user["id"])


@router.get("/{review_id}", response_model=Review)
def get_review(review_id: int):
    try:
        return reviews_service.get_review(review_id)
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from None


@router.post("", response_model=Review, status_code=201)
def create_review(data: ReviewCreate, user: dict = Depends(get_current_buyer)):
    # Review one of your completed orders, once.
    try:
        return reviews_service.create_review(data, user["id"])
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from None
    except ForbiddenError as error:
        raise HTTPException(status_code=403, detail=str(error)) from None
    except ConflictError as error:
        raise HTTPException(status_code=409, detail=str(error)) from None


@router.patch("/{review_id}", response_model=Review)
def update_review(review_id: int, data: ReviewUpdate, user: dict = Depends(get_current_buyer)):
    try:
        return reviews_service.update_review(review_id, data, user["id"])
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from None
    except ForbiddenError as error:
        raise HTTPException(status_code=403, detail=str(error)) from None


@router.delete("/{review_id}", status_code=204)
def delete_review(review_id: int, user: dict = Depends(get_current_buyer)):
    try:
        reviews_service.delete_review(review_id, user["id"])
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from None
    except ForbiddenError as error:
        raise HTTPException(status_code=403, detail=str(error)) from None
    return Response(status_code=204)
