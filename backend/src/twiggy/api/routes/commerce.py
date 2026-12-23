from fastapi import APIRouter
from pydantic import BaseModel

from ...services import cart, catalog, orders
from ..deps import CurrentUser, DbSession

router = APIRouter(prefix="/api")


class CartChange(BaseModel):
    dish_id: str
    quantity: int = 1
    replace_cart: bool = False


class PreviewRequest(BaseModel):
    acknowledge_high_value: bool = False


class PlaceRequest(BaseModel):
    confirmation_id: str


@router.get("/restaurants")
def search(user: CurrentUser, db: DbSession, query: str | None = None, cuisine: str | None = None,
           veg_only: bool = False, max_price: int | None = None, min_rating: float | None = None,
           max_eta: int | None = None):
    return catalog.search(db, user, query, cuisine, veg_only, max_price, min_rating, max_eta)


@router.get("/restaurants/{restaurant_id}/menu")
def menu(restaurant_id: str, user: CurrentUser, db: DbSession):
    return catalog.menu(db, user, restaurant_id)


@router.get("/cart")
def view_cart(user: CurrentUser, db: DbSession):
    return cart.view(db, user)


@router.post("/cart")
def change_cart(body: CartChange, user: CurrentUser, db: DbSession):
    return cart.add(db, user, body.dish_id, body.quantity, replace_cart=body.replace_cart)


@router.post("/orders/preview")
def preview(body: PreviewRequest, user: CurrentUser, db: DbSession):
    return orders.preview(db, user, acknowledge_high_value=body.acknowledge_high_value)


@router.post("/orders")
def place(body: PlaceRequest, user: CurrentUser, db: DbSession):
    return orders.place(db, user, body.confirmation_id)


@router.get("/orders/{order_id}")
def track(order_id: int, user: CurrentUser, db: DbSession):
    return orders.track(db, user, order_id)


@router.post("/orders/{order_id}/cancel")
def cancel(order_id: int, user: CurrentUser, db: DbSession):
    return orders.cancel(db, user, order_id)
