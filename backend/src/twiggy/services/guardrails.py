"""The safety and availability rules. Pure functions: no database, easy to test."""

import math
import os
from datetime import datetime
from zoneinfo import ZoneInfo

from ..core.constants import normalise_allergens

HIGH_VALUE = 2000


class Rejected(Exception):
    """A rule blocked the action. The message is safe to show the user."""


def now_ist() -> datetime:
    """FAKE_NOW (ISO time, IST) lets evals run at any hour. Never set it in production."""
    fake = os.getenv("FAKE_NOW")
    tz = ZoneInfo("Asia/Kolkata")
    return datetime.fromisoformat(fake).replace(tzinfo=tz) if fake else datetime.now(tz)


def violations(user, dish, extra_allergens=()) -> list[str]:
    """Extra allergens can only tighten the profile, never loosen it."""
    blocked = set(user.allergens) | set(normalise_allergens(list(extra_allergens)))
    found = [f"contains {a}" for a in sorted(blocked & set(dish.allergens))]
    allowed = {
        "veg": dish.veg_type == "veg",
        "jain": dish.veg_type == "veg" and dish.jain_friendly,
        "eggetarian": dish.veg_type in ("veg", "egg"),
        "nonveg": True,
    }[user.diet]
    if not allowed:
        found.append(f"not allowed on a {user.diet} diet")
    return found


def is_open(restaurant, now: datetime) -> bool:
    start, end = restaurant.open_hours.split("-")
    t = now.strftime("%H:%M")
    within = start <= t < end if start < end else t >= start or t < end
    return restaurant.is_open and within


def eta_minutes(user, restaurant, prep_minutes: int) -> int:
    """Prep time plus straight-line distance at 20 km/h (3 min per km)."""
    lat1, lat2 = math.radians(user.lat), math.radians(restaurant.lat)
    dlng = math.radians(restaurant.lng - user.lng)
    a = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlng / 2) ** 2
    return prep_minutes + math.ceil(2 * 6371 * math.asin(math.sqrt(a)) * 3)
