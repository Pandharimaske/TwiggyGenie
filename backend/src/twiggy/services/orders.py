"""Preview, place, track, cancel. place() is the only code that creates an order."""

import hashlib
import json
import os
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, select

from ..db.models import CartItem, Confirmation, Order
from . import cart
from .guardrails import HIGH_VALUE, Rejected, eta_minutes

TTL = timedelta(minutes=10)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _validated(db, user, exclude_allergens=()):
    """Re-check every rule against the current cart, profile and clock."""
    rows = cart.items(db, user)
    if not rows:
        raise Rejected("Cart is empty")
    for row in rows:
        restaurant = cart.check(db, user, row.dish, exclude_allergens)
    snapshot = cart.view(db, user)
    eta = eta_minutes(user, restaurant, max(r.dish.prep_minutes for r in rows))
    payload = [snapshot["items"], user.address, user.lat, user.lng]
    digest = hashlib.sha256(json.dumps(payload).encode()).hexdigest()
    return snapshot, eta, digest


def preview(db, user, exclude_allergens=(), max_total=None, acknowledge_high_value=False) -> dict:
    snapshot, eta, digest = _validated(db, user, exclude_allergens)
    total = snapshot["total"]
    if max_total is not None and total > max_total:
        raise Rejected(f"Total ₹{total} is over the ₹{max_total} limit")
    result = snapshot | {"eta_minutes": eta, "address": user.address, "confirmation_id": None, "warnings": []}
    if total > user.budget:
        result["warnings"].append(f"Over your usual budget of ₹{user.budget}")
    # The acknowledgement counts only if this same cart was already flagged, so it takes two previews.
    flag_id = f"hv-{user.id}-{digest[:32]}"
    flag = db.get(Confirmation, flag_id) if total > HIGH_VALUE else None
    flagged = flag is not None and flag.expires_at > _now()
    if total > HIGH_VALUE and not (acknowledge_high_value and flagged):
        # used_at is set, so place() can never accept this row as a confirmation
        db.merge(Confirmation(id=flag_id, user_id=user.id, cart_hash=digest, total=total,
                              expires_at=_now() + TTL, used_at=_now()))
        db.commit()
        result["warnings"].append(
            f"Total is above ₹{HIGH_VALUE}. Ask the user, then preview again with acknowledge_high_value=true."
        )
        return result
    confirmation = Confirmation(
        id=secrets.token_urlsafe(16), user_id=user.id, cart_hash=digest,
        total=total, expires_at=_now() + TTL,
    )
    db.add(confirmation)
    db.commit()
    return result | {"confirmation_id": confirmation.id}


def place(db, user, confirmation_id: str) -> dict:
    # Row lock: two concurrent calls cannot both use one confirmation.
    c = db.scalar(select(Confirmation).where(Confirmation.id == confirmation_id).with_for_update())
    if not c or c.user_id != user.id:
        raise Rejected("Unknown confirmation id. Call preview_order first.")
    if c.used_at or c.expires_at < _now():
        raise Rejected("Confirmation already used or expired. Preview the order again.")
    snapshot, eta, digest = _validated(db, user)
    if digest != c.cart_hash:
        raise Rejected("Cart or address changed since the preview. Preview the order again.")
    order = Order(
        user_id=user.id, restaurant_id=snapshot["restaurant_id"], confirmation_id=c.id,
        items=snapshot["items"], total=snapshot["total"], eta_minutes=eta,
    )
    c.used_at = _now()
    db.add(order)
    db.execute(delete(CartItem).where(CartItem.user_id == user.id))
    db.commit()
    return _out(order)


def _out(order) -> dict:
    fields = ("id", "status", "restaurant_id", "items", "total", "eta_minutes")
    return {f: getattr(order, f) for f in fields}


def history(db, user, limit: int = 5) -> list[dict]:
    """The user's recent orders, newest first."""
    rows = db.scalars(select(Order).where(Order.user_id == user.id).order_by(Order.id.desc()).limit(limit))
    return [_out(_refresh(db, order)) for order in rows]


def _refresh(db, order):
    """The simulator: status follows elapsed time. ORDER_SPEED=60 makes a minute pass per second."""
    if order.status not in ("CANCELLED", "DELIVERED"):
        minutes = (_now() - order.created_at).total_seconds() / 60 * float(os.getenv("ORDER_SPEED", "1"))
        eta = order.eta_minutes
        order.status = (
            "PLACED" if minutes < 1
            else "ACCEPTED" if minutes < 3
            else "PREPARING" if minutes < eta * 0.6
            else "OUT_FOR_DELIVERY" if minutes < eta
            else "DELIVERED"
        )
        db.commit()
    return order


def track(db, user, order_id: int) -> dict:
    order = db.get(Order, order_id)
    if not order or order.user_id != user.id:
        raise Rejected("Order not found")
    return _out(_refresh(db, order))


def cancel(db, user, order_id: int) -> dict:
    if track(db, user, order_id)["status"] not in ("PLACED", "ACCEPTED"):
        raise Rejected("This order can no longer be cancelled")
    order = db.get(Order, order_id)
    order.status = "CANCELLED"
    db.commit()
    return _out(order)
