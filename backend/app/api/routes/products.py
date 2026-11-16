# Product endpoints
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, Response

from app.core.security import get_current_seller
from app.schemas.products import (
    CatalogPage, CatalogSort, Product, ProductCategory, ProductCreate, ProductUpdate,
)
from app.services import products as products_service
from app.services.errors import ForbiddenError, NotFoundError

router = APIRouter(prefix="/api/products", tags=["Products"])


@router.get("", response_model=list[Product])
def list_products(seller_user_id: int | None = Query(default=None, alias="sellerUserId", gt=0)):
    return products_service.list_products(seller_user_id)


# Marketplace catalog: products buyers can order right now (active, and in stock).
# Every parameter is optional, e.g.
#   /api/products/catalog?q=tomato&category=Vegetables&category=Fruit&maxPrice=5
#       &onSale=true&sort=price_asc&page=2&pageSize=20
# Registered before /{product_id}, so "catalog" is not read as a product id.
@router.get("/catalog", response_model=CatalogPage)
def list_catalog(
    q: str | None = Query(default=None, max_length=100,
                          description="Search product name, description, listing title and store name"),
    category: list[ProductCategory] | None = Query(default=None, description="Repeat for several"),
    store_id: int | None = Query(default=None, alias="storeId", gt=0),
    seller_user_id: int | None = Query(default=None, alias="sellerUserId", gt=0),
    city: str | None = Query(default=None, max_length=100, description="Store's city"),
    min_price: Decimal | None = Query(default=None, alias="minPrice", ge=0, description="Sale price"),
    max_price: Decimal | None = Query(default=None, alias="maxPrice", ge=0, description="Sale price"),
    on_sale: bool = Query(default=False, alias="onSale", description="Only products with a promotion"),
    sort: CatalogSort = "newest",
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, alias="pageSize", ge=1, le=100),
):
    if min_price is not None and max_price is not None and min_price > max_price:
        raise HTTPException(status_code=422, detail="minPrice cannot be greater than maxPrice")

    filters = {
        "q": q.strip() if q else None,
        "categories": category,
        "store_id": store_id,
        "seller_user_id": seller_user_id,
        "city": city.strip() if city else None,
        "min_price": min_price,
        "max_price": max_price,
        "on_sale": on_sale,
    }
    return products_service.list_catalog(filters, sort, page, page_size)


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
