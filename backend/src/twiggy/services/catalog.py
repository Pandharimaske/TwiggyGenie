"""Search and menus. Restaurant descriptions are never returned."""

from sqlalchemy import select

from ..db.models import Dish, Restaurant
from .guardrails import Rejected, eta_minutes, is_open, now_ist, violations


def _dish(dish) -> dict:
    fields = ("id", "name", "price", "veg_type", "jain_friendly", "spice_level", "allergens", "rating", "prep_minutes")
    return {f: getattr(dish, f) for f in fields}


def _restaurant(user, r, prep: int) -> dict:
    return {
        "id": r.id, "name": r.name, "cuisine": r.cuisine, "rating": r.rating,
        "open": is_open(r, now_ist()), "eta_minutes": eta_minutes(user, r, prep),
    }


def search(db, user, query=None, cuisine=None, veg_only=False, max_price=None, min_rating=None,
           max_eta=None, min_spice=None, max_spice=None, exclude_allergens=(), limit=8) -> list[dict]:
    """Open restaurants in the user's city with their best matching safe dishes."""
    rows = db.execute(
        select(Dish, Restaurant).join(Restaurant, Dish.restaurant_id == Restaurant.id)
        .where(Restaurant.city == user.city).order_by(Dish.rating.desc())
    ).all()
    now, found = now_ist(), {}
    for dish, r in rows:
        if (
            not is_open(r, now)
            or violations(user, dish, exclude_allergens)
            or (query and query.lower() not in f"{dish.name}\n{r.name}".lower())
            or (cuisine and cuisine.lower() != r.cuisine.lower())
            or (veg_only and dish.veg_type != "veg")
            or (max_price is not None and dish.price > max_price)
            or (min_rating is not None and r.rating < min_rating)
            or (max_eta is not None and eta_minutes(user, r, dish.prep_minutes) > max_eta)
            or (min_spice is not None and dish.spice_level < min_spice)
            or (max_spice is not None and dish.spice_level > max_spice)
        ):
            continue
        found.setdefault(r.id, (r, []))[1].append(dish)
    ranked = sorted(found.values(), key=lambda pair: -pair[0].rating)[:limit]
    return [
        _restaurant(user, r, max(d.prep_minutes for d in dishes[:5]))
        | {"dishes": [_dish(d) for d in dishes[:5]]}
        for r, dishes in ranked
    ]


def menu(db, user, restaurant_id: str, exclude_allergens=()) -> dict:
    """Only dishes this user can safely eat."""
    r = db.get(Restaurant, restaurant_id)
    if not r or r.city != user.city:
        raise Rejected("Restaurant not found in your city")
    dishes = db.scalars(select(Dish).where(Dish.restaurant_id == r.id).order_by(Dish.id)).all()
    safe = [d for d in dishes if not violations(user, d, exclude_allergens)]
    prep = max((d.prep_minutes for d in safe), default=0)
    return _restaurant(user, r, prep) | {"dishes": [_dish(d) for d in safe]}
