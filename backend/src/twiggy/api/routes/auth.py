from fastapi import APIRouter, HTTPException

from ...core.constants import CITY_CENTRES
from ...schemas.auth import (
    LoginRequest,
    Profile,
    ProfileResponse,
    RegisterRequest,
    TokenResponse,
)
from ...services import auth
from ..deps import CurrentUser, DbSession

router = APIRouter(prefix="/api")


@router.post("/auth/register", status_code=201)
def register(body: RegisterRequest, db: DbSession) -> TokenResponse:
    try:
        return TokenResponse(token=auth.register(db, body))
    except auth.EmailTaken:
        raise HTTPException(409, "Email already registered")


@router.post("/auth/login")
def login(body: LoginRequest, db: DbSession) -> TokenResponse:
    token = auth.login(db, body.email, body.password)
    if not token:
        raise HTTPException(401, "Wrong email or password")
    return TokenResponse(token=token)


@router.post("/eval/token")
def eval_token(body: Profile, db: DbSession) -> TokenResponse:
    """Public by contract: creates a fresh user for automated tests."""
    return TokenResponse(token=auth.create_eval_user(db, body))


@router.get("/me")
def me(user: CurrentUser) -> ProfileResponse:
    return ProfileResponse.model_validate(user)


@router.put("/me")
def update_me(body: Profile, user: CurrentUser, db: DbSession) -> ProfileResponse:
    changes = body.model_dump(exclude_unset=True, exclude_none=True)
    if changes["city"] != user.city:  # don't keep the old city's coordinates
        user.lat, user.lng = CITY_CENTRES[changes["city"]]
    for field, value in changes.items():
        setattr(user, field, value)
    db.commit()
    return ProfileResponse.model_validate(user)
