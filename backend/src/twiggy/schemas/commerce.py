"""Typed outputs for MCP tools (and later the agent)."""

from pydantic import BaseModel


class Dish(BaseModel):
    id: str
    name: str
    price: int
    veg_type: str
    jain_friendly: bool
    spice_level: int
    allergens: list[str]
    rating: float
    prep_minutes: int


class Restaurant(BaseModel):
    id: str
    name: str
    cuisine: str
    rating: float
    open: bool
    eta_minutes: int
    dishes: list[Dish]


class CartLine(BaseModel):
    dish_id: str
    name: str
    price: int
    quantity: int
    line_total: int


class Cart(BaseModel):
    restaurant_id: str | None
    restaurant_name: str | None
    items: list[CartLine]
    total: int


class Preview(Cart):
    eta_minutes: int
    address: str
    confirmation_id: str | None
    warnings: list[str]


class Order(BaseModel):
    id: int
    status: str
    restaurant_id: str
    items: list[CartLine]
    total: int
    eta_minutes: int
