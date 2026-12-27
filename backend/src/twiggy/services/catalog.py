"""Search and menus. Restaurant descriptions are never returned."""

import re

from .guardrails import Rejected, eta_minutes, is_open, now_ist, violations
from .store import catalogue


def _dish(dish) -> dict:
    fields = ("id", "name", "price", "veg_type", "jain_friendly", "spice_level", "allergens", "rating", "prep_minutes")
    return {f: getattr(dish, f) for f in fields}


def _restaurant(user, r, prep: int, now) -> dict:
    return {
        "id": r.id, "name": r.name, "cuisine": r.cuisine, "rating": r.rating,
        "open": is_open(r, now), "eta_minutes": eta_minutes(user, r, prep),
    }


def _words(query: str | None) -> list[str]:
    """Every word must appear; a plural s is ignored ("biryanis" finds "Biryani")."""
    return [w[:-1] if len(w) > 3 and w.endswith("s") else w for w in (query or "").lower().split()]


def _variety(dishes: list, count: int = 5) -> list:
    """One variant per dish name first, so "(Large)" and "(Combo)" copies don't crowd out other dishes."""
    first, rest, seen = [], [], set()
    for dish in dishes:
        base = re.sub(r" \(.*\)$", "", dish.name)
        (rest if base in seen else first).append(dish)
        seen.add(base)
    return (first + rest)[:count]


def search(db, user, query=None, cuisine=None, veg_only=False, max_price=None, min_rating=None,
           max_eta=None, min_spice=None, max_spice=None, exclude_allergens=(), limit=8,
           sort_by="rating") -> list[dict]:
    """Open restaurants in the user's city with their best matching safe dishes."""
    restaurants, menus = catalogue(db)
    now, words, found = now_ist(), _words(query), []
    for r in restaurants.values():
        if (
            r.city != user.city
            or not is_open(r, now)
            or (cuisine and cuisine.lower() != r.cuisine.lower())
            or (min_rating is not None and r.rating < min_rating)
        ):
            continue
        matched = [
            d for d in menus[r.id]
            if all(w in f"{d.name} {r.name}".lower() for w in words)
            and not (veg_only and d.veg_type != "veg")
            and (max_price is None or d.price <= max_price)
            and (min_spice is None or d.spice_level >= min_spice)
            and (max_spice is None or d.spice_level <= max_spice)
            and (max_eta is None or eta_minutes(user, r, d.prep_minutes) <= max_eta)
            and not violations(user, d, exclude_allergens)
        ]
        if not matched:
            continue
        key = {"price": lambda d: (d.price, -d.rating), "eta": lambda d: (d.prep_minutes, -d.rating)}.get(
            sort_by, lambda d: (-d.rating, d.price))
        dishes = _variety(sorted(matched, key=key))
        found.append((r, dishes, _restaurant(user, r, max(d.prep_minutes for d in dishes), now)))

    order = {
        "price": lambda f: (f[1][0].price, -f[0].rating),
        "eta": lambda f: (f[2]["eta_minutes"], -f[0].rating),
    }.get(sort_by, lambda f: (-f[0].rating, f[2]["eta_minutes"]))
    return [summary | {"dishes": [_dish(d) for d in dishes]} for _, dishes, summary in sorted(found, key=order)[:limit]]


def menu(db, user, restaurant_id: str, exclude_allergens=()) -> dict:
    """Only dishes this user can safely eat."""
    restaurants, menus = catalogue(db)
    r = restaurants.get(restaurant_id)
    if not r or r.city != user.city:
        raise Rejected("Restaurant not found in your city")
    safe = [d for d in menus[r.id] if not violations(user, d, exclude_allergens)]
    prep = max((d.prep_minutes for d in safe), default=0)
    return _restaurant(user, r, prep, now_ist()) | {"dishes": [_dish(d) for d in safe]}
