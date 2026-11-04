# Seller promotion endpoints
from fastapi import APIRouter, Depends, HTTPException, Response

from app.core.security import get_current_seller
from app.schemas.promotions import Promotion, PromotionCreate, PromotionUpdate
from app.services import promotions as promotions_service
from app.services.errors import BadRequestError, ForbiddenError, NotFoundError

router = APIRouter(prefix="/api/promotions", tags=["Promotions"])


@router.get("", response_model=list[Promotion])
def list_promotions(user: dict = Depends(get_current_seller)):
    return promotions_service.list_promotions(user["id"])


@router.get("/{promotion_id}", response_model=Promotion)
def get_promotion(promotion_id: int, user: dict = Depends(get_current_seller)):
    try:
        return promotions_service.get_promotion(promotion_id, user["id"])
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from None
    except ForbiddenError as error:
        raise HTTPException(status_code=403, detail=str(error)) from None


@router.post("", response_model=Promotion, status_code=201)
def create_promotion(data: PromotionCreate, user: dict = Depends(get_current_seller)):
    try:
        return promotions_service.create_promotion(data, user["id"])
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from None
    except ForbiddenError as error:
        raise HTTPException(status_code=403, detail=str(error)) from None
    except BadRequestError as error:
        raise HTTPException(status_code=400, detail=str(error)) from None


@router.patch("/{promotion_id}", response_model=Promotion)
def update_promotion(promotion_id: int, data: PromotionUpdate, user: dict = Depends(get_current_seller)):
    try:
        return promotions_service.update_promotion(promotion_id, data, user["id"])
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from None
    except ForbiddenError as error:
        raise HTTPException(status_code=403, detail=str(error)) from None


@router.delete("/{promotion_id}", status_code=204)
def deactivate_promotion(promotion_id: int, user: dict = Depends(get_current_seller)):
    try:
        promotions_service.deactivate_promotion(promotion_id, user["id"])
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from None
    except ForbiddenError as error:
        raise HTTPException(status_code=403, detail=str(error)) from None
    return Response(status_code=204)
