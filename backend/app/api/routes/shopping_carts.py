from fastapi import APIRouter, Depends, HTTPException

from app.core.security import get_current_buyer
from app.schemas.shopping_carts import ShoppingCart
from app.services import shopping_carts as carts_service
from app.services.errors import NotFoundError


router = APIRouter(prefix="/api/cart", tags=["Shopping Cart"])


@router.get("", response_model=ShoppingCart)
def get_cart(user: dict = Depends(get_current_buyer)):
    return carts_service.get_cart(user["id"])


@router.put("", response_model=ShoppingCart)
def save_cart(cart: ShoppingCart, user: dict = Depends(get_current_buyer)):
    try:
        return carts_service.save_cart(user["id"], cart)
    except NotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from None
