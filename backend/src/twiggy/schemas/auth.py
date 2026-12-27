from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from ..core.constants import CITY_CENTRES, normalise_allergens

Diet = Literal["veg", "jain", "eggetarian", "nonveg"]


class Profile(BaseModel):
    """Also the body of POST /api/eval/token."""

    diet: Diet
    allergens: list[str] = []
    city: str
    budget: int = Field(500, gt=0)
    address: str | None = None
    lat: float | None = Field(None, ge=-90, le=90)
    lng: float | None = Field(None, ge=-180, le=180)

    @field_validator("allergens")
    @classmethod
    def check_allergens(cls, value: list[str]) -> list[str]:
        # never fail sign-up or the eval token over an allergen word we don't know
        return normalise_allergens(value, keep_unknown=True)

    @field_validator("city")
    @classmethod
    def check_city(cls, value: str) -> str:
        name = {"bangalore": "Bengaluru"}.get(value.strip().lower(), value.strip().title())
        if name not in CITY_CENTRES:
            raise ValueError(f"Unsupported city. Choose from {sorted(CITY_CENTRES)}")
        return name


class RegisterRequest(Profile):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    address: str = Field(min_length=3)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(max_length=128)


class TokenResponse(BaseModel):
    token: str


class ProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    diet: Diet
    allergens: list[str]
    city: str
    budget: int
    address: str
    lat: float
    lng: float
