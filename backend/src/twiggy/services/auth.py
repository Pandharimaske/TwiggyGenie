"""Users and tokens. Used by REST and, via user_for_token, by the MCP server."""

import uuid

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..core.constants import CITY_CENTRES
from ..core.security import hash_password, hash_token, new_token, verify_password
from ..db.models import ApiToken, User
from ..schemas.auth import Profile, RegisterRequest


class EmailTaken(Exception):
    pass


def _create_user(db: Session, profile: Profile, email: str, password_hash: str | None) -> User:
    lat, lng = CITY_CENTRES[profile.city]
    user = User(
        email=email,
        password_hash=password_hash,
        diet=profile.diet,
        allergens=profile.allergens,
        budget=profile.budget,
        city=profile.city,
        address=profile.address or f"{profile.city} city centre",
        lat=profile.lat if profile.lat is not None else lat,
        lng=profile.lng if profile.lng is not None else lng,
    )
    db.add(user)
    db.flush()
    return user


def _issue_token(db: Session, user_id: int) -> str:
    token = new_token()
    db.add(ApiToken(token_hash=hash_token(token), user_id=user_id))
    return token


def register(db: Session, data: RegisterRequest) -> str:
    try:
        user = _create_user(db, data, data.email.lower(), hash_password(data.password))
    except IntegrityError:
        db.rollback()
        raise EmailTaken
    token = _issue_token(db, user.id)
    db.commit()
    return token


def login(db: Session, email: str, password: str) -> str | None:
    user = db.scalar(select(User).where(User.email == email.lower()))
    if not user or not user.password_hash or not verify_password(user.password_hash, password):
        return None
    token = _issue_token(db, user.id)
    db.commit()
    return token


def create_eval_user(db: Session, profile: Profile) -> str:
    user = _create_user(db, profile, f"eval-{uuid.uuid4().hex}@twiggy.invalid", None)
    token = _issue_token(db, user.id)
    db.commit()
    return token


# token hash -> user id. Tokens are never revoked, so entries cannot go stale.
_user_ids: dict[str, int] = {}


def user_id_for_token(db: Session, token: str) -> int | None:
    digest = hash_token(token)
    if digest not in _user_ids:
        row = db.get(ApiToken, digest)
        if not row:
            return None
        _user_ids[digest] = row.user_id
    return _user_ids[digest]


def user_for_token(db: Session, token: str) -> User | None:
    user_id = user_id_for_token(db, token)
    return db.get(User, user_id) if user_id else None
