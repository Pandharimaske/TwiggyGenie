"""In-memory copy of the catalogue. It only changes when re-seeded, which needs a restart."""

from sqlalchemy import select

from ..db.models import Dish, Restaurant

_cache = None


def catalogue(db) -> tuple[dict, dict]:
    """(restaurants by id, dishes by restaurant id), loaded once per process."""
    global _cache
    if _cache is None:
        restaurants = {r.id: r for r in db.scalars(select(Restaurant))}
        dishes: dict = {rid: [] for rid in restaurants}
        for dish in db.scalars(select(Dish).order_by(Dish.id)):
            dishes[dish.restaurant_id].append(dish)
        for obj in [*restaurants.values(), *(d for group in dishes.values() for d in group)]:
            db.expunge(obj)  # detached: safe to share between requests
        _cache = restaurants, dishes
    return _cache
