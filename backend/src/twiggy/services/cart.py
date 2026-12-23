"""One cart per user, one restaurant per cart."""

from sqlalchemy import delete, select

from ..db.models import CartItem, Dish, Restaurant
from .guardrails import Rejected, is_open, now_ist, violations


def items(db, user) -> list[CartItem]:
    return list(db.scalars(select(CartItem).where(CartItem.user_id == user.id).order_by(CartItem.dish_id)))


def view(db, user) -> dict:
    rows = items(db, user)
    lines = [
        {"dish_id": i.dish_id, "name": i.dish.name, "price": i.dish.price,
         "quantity": i.quantity, "line_total": i.dish.price * i.quantity}
        for i in rows
    ]
    restaurant = db.get(Restaurant, rows[0].dish.restaurant_id) if rows else None
    return {
        "restaurant_id": restaurant.id if restaurant else None,
        "restaurant_name": restaurant.name if restaurant else None,
        "items": lines,
        "total": sum(line["line_total"] for line in lines),
    }


def check(db, user, dish, exclude_allergens=()) -> Restaurant:
    restaurant = db.get(Restaurant, dish.restaurant_id)
    if restaurant.city != user.city:
        raise Rejected("That restaurant does not deliver in your city")
    if not is_open(restaurant, now_ist()):
        raise Rejected(f"{restaurant.name} is closed right now")
    if found := violations(user, dish, exclude_allergens):
        raise Rejected(f"{dish.name} {', '.join(found)}")
    return restaurant


def add(db, user, dish_id: str, quantity: int = 1, exclude_allergens=(), replace_cart=False) -> dict:
    """Adds quantity to the line. A negative quantity reduces it; reaching 0 removes it."""
    dish = db.get(Dish, dish_id)
    if not dish:
        raise Rejected("Dish not found")
    line = db.get(CartItem, (user.id, dish_id))
    new_quantity = (line.quantity if line else 0) + quantity
    if new_quantity > 100:
        raise Rejected("Maximum 100 of one dish")
    if new_quantity <= 0:
        if line:
            db.delete(line)
    else:
        check(db, user, dish, exclude_allergens)
        others = {i.dish.restaurant_id for i in items(db, user)} - {dish.restaurant_id}
        if others:
            if not replace_cart:
                raise Rejected("Cart has items from another restaurant. Ask the user before replacing it.")
            db.execute(delete(CartItem).where(CartItem.user_id == user.id))
            line = None
        if line:
            line.quantity = new_quantity
        else:
            db.add(CartItem(user_id=user.id, dish_id=dish_id, quantity=new_quantity))
    db.commit()
    return view(db, user)
