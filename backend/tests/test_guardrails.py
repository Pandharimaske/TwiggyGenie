from datetime import datetime
from types import SimpleNamespace as NS

import pytest

from twiggy.services.guardrails import is_open, violations


def user(diet="nonveg", allergens=()):
    return NS(diet=diet, allergens=list(allergens))


def dish(veg_type="veg", jain=False, allergens=()):
    return NS(veg_type=veg_type, jain_friendly=jain, allergens=list(allergens))


@pytest.mark.parametrize("diet,d,ok", [
    ("veg", dish("egg"), False),
    ("veg", dish("nonveg"), False),
    ("jain", dish("veg", jain=False), False),
    ("jain", dish("veg", jain=True), True),
    ("eggetarian", dish("egg"), True),
    ("eggetarian", dish("nonveg"), False),
])
def test_diet(diet, d, ok):
    assert (not violations(user(diet), d)) is ok


def test_profile_and_chat_allergens_both_block():
    d = dish(allergens=["peanut", "soy"])
    assert len(violations(user(allergens=["peanut"]), d, ["soya"])) == 2


def test_unknown_allergen_is_not_silently_ignored():
    with pytest.raises(ValueError):
        violations(user(), dish(), ["sesame"])


@pytest.mark.parametrize("hours,time,expected", [
    ("10:00-23:00", "09:59", False),
    ("10:00-23:00", "22:59", True),
    ("18:00-02:00", "01:30", True),
    ("18:00-02:00", "12:00", False),
])
def test_opening_hours(hours, time, expected):
    now = datetime.fromisoformat(f"2026-12-24T{time}")
    assert is_open(NS(open_hours=hours, is_open=True), now) is expected
