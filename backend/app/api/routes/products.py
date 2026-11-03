# Product endpoints
from fastapi import APIRouter, Depends, HTTPException, Query, Response

from app.core.security import get_current_seller
from app.schemas.products import Product, ProductCreate, ProductUpdate
from app.services import products as products_service
from app.services.errors import ForbiddenError, NotFoundError

router = APIRouter(prefix="/api/products", tags=["Products"])


@router.get("", response_model=list[Product])
def list_products(seller_user_id: int | None = Query(default=None, alias="sellerUserId", gt=0)):
    return products_service.list_products(seller_user_id)


# Register /mine before /{product_id}, as with stores.
@router.get("/mine", response_model=list[Product])
def list_my_products(user: dict = Depends(get_current_seller)):
    return products_service.list_my_products(user["id"])


@router.get("/{product_id}", response_model=Product)
def get_product(product_id: int):
    try:
        return products_service.get_product(product_id)
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from None


@router.post("", response_model=Product, status_code=201)
def create_product(data: ProductCreate, user: dict = Depends(get_current_seller)):
    try:
        return products_service.create_product(data, user["id"])
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from None
    except ForbiddenError as error:
        raise HTTPException(status_code=403, detail=str(error)) from None


@router.patch("/{product_id}", response_model=Product)
def update_product(product_id: int, data: ProductUpdate, user: dict = Depends(get_current_seller)):
    try:
        return products_service.update_product(product_id, data, user["id"])
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from None
    except ForbiddenError as error:
        raise HTTPException(status_code=403, detail=str(error)) from None


@router.delete("/{product_id}", status_code=204)
def deactivate_product(product_id: int, user: dict = Depends(get_current_seller)):
    try:
        products_service.deactivate_product(product_id, user["id"])
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from None
    except ForbiddenError as error:
        raise HTTPException(status_code=403, detail=str(error)) from None
    return Response(status_code=204)
