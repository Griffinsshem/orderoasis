"""
Shared demo accounts ("Try the demo" on the login page).

Security model:
  * Off unless DEMO_CUSTOMER_EMAIL / DEMO_OWNER_EMAIL are set on the server.
  * The browser never sees a password. The server signs the visitor in directly.
  * Only the exact role configured for each slot can be entered; an admin or driver
    account can never be reached this way, even if it is misconfigured.
  * Accounts with two-factor authentication on are refused.
  * Demo accounts cannot change their password, profile or 2FA, and cannot be reset by
    email, so one visitor cannot lock out or deface the account for the next.
"""
import logging
from typing import Optional

from flask import current_app

from app.models.user import User, UserRole

logger = logging.getLogger(__name__)

# slot name sent by the browser -> (config key, role the account must have)
SLOTS = {
    "customer": ("DEMO_CUSTOMER_EMAIL", UserRole.CUSTOMER),
    "owner": ("DEMO_OWNER_EMAIL", UserRole.RESTAURANT_OWNER),
}

DEMO_LOCKED_MESSAGE = (
    "This is a shared demo account, so this is switched off. "
    "Create your own account to change settings."
)


def _configured(slot: str) -> str:
    key, _ = SLOTS[slot]
    return (current_app.config.get(key) or "").strip().lower()


def demo_login_enabled() -> bool:
    return any(_configured(slot) for slot in SLOTS)


def is_demo_email(email: Optional[str]) -> bool:
    email = (email or "").strip().lower()
    return bool(email) and any(email == _configured(slot) for slot in SLOTS)


def is_demo_user(user: Optional[User]) -> bool:
    return user is not None and is_demo_email(user.email)


def find_demo_user(slot: str) -> Optional[User]:
    """Return the user for a demo slot, or None if it is not safe to sign in as them."""
    if slot not in SLOTS:
        return None
    email = _configured(slot)
    if not email:
        return None
    _, required_role = SLOTS[slot]
    user = User.query.filter_by(email=email).first()
    if user is None or user.deleted_at is not None:
        logger.warning("Demo slot %s points at a missing or deleted account", slot)
        return None
    if user.role != required_role:
        logger.error("Demo slot %s is configured with an account of the wrong role", slot)
        return None
    if user.totp_enabled:
        logger.error("Demo slot %s account has 2FA on and cannot be used", slot)
        return None
    return user
