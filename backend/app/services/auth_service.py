"""
Authentication service — business logic for register, login, 2FA, logout, tokens.
No Flask route objects here; pure service functions called by blueprints.
"""
import logging
import os
from datetime import datetime, timezone, timedelta
from typing import Optional

import pyotp
from flask import current_app
from flask_jwt_extended import (
    create_access_token,
    create_refresh_token,
    get_jwt,
    get_jwt_identity,
)

from app.extensions import db
from app.models.user import User, UserRole
from app.utils.security import (
    generate_email_verification_token,
    verify_email_token,
    generate_password_reset_token,
    verify_password_reset_token,
    password_fingerprint,
    token_claimed_user_id,
)
from .email_service import (
    send_verification_email,
    send_password_reset_email,
)

logger = logging.getLogger(__name__)


class AuthError(Exception):
    """Raised when authentication logic fails; caught by route handlers."""
    def __init__(self, message: str, status_code: int = 400, code: Optional[str] = None):
        super().__init__(message)
        self.status_code = status_code
        self.code = code  # machine-readable reason the frontend can branch on


def register_user(
    email: str,
    password: str,
    first_name: str,
    last_name: str,
    phone: Optional[str] = None,
    role: UserRole = UserRole.CUSTOMER,
) -> User:
    """Create a new user. Raises AuthError on duplicate email."""
    existing = User.query.filter_by(email=email).first()
    if existing:
        raise AuthError("An account with this email already exists.", 409)

    user = User(
        email=email,
        first_name=first_name,
        last_name=last_name,
        phone=phone,
        role=role,
    )
    user.set_password(password)
    verification_required = current_app.config.get("REQUIRE_EMAIL_VERIFICATION", True)
    if not verification_required:
        user.is_verified = True  # demo mode: no email step, sign in straight away
    db.session.add(user)
    db.session.flush()  # get UUID before commit

    token = generate_email_verification_token(str(user.id))
    db.session.commit()

    if not verification_required:
        return user

    try:
        send_verification_email(user.email, user.first_name, token)
    except Exception:
        logger.warning("Verification email failed for user %s", user.id)

    return user


def verify_email(token: str) -> User:
    """Mark email as verified. Raises AuthError on bad/expired token."""
    user_id = verify_email_token(token)
    if not user_id:
        raise AuthError("Verification link is invalid or has expired.", 400)

    user = User.query.get(user_id)
    if not user or user.deleted_at:
        raise AuthError("User not found.", 404)
    if user.is_email_verified:
        raise AuthError("Email is already verified.", 400, code="already_verified")

    user.is_email_verified = True
    db.session.commit()
    return user


def authenticate_user(email: str, password: str) -> tuple[User, bool]:
    """
    Validate credentials.
    Returns (user, requires_2fa).
    Raises AuthError on failure.
    """
    user = User.query.filter_by(email=email).first()

    # Always run password check to prevent timing oracle
    if user is None:
        # Fake bcrypt work
        import bcrypt
        bcrypt.checkpw(b"placeholder", bcrypt.hashpw(b"placeholder", bcrypt.gensalt(4)))
        raise AuthError("Invalid email or password.", 401)

    if user.deleted_at:
        raise AuthError("Invalid email or password.", 401)

    if user.is_locked():
        raise AuthError(
            "Account is temporarily locked due to multiple failed login attempts. "
            "Please try again later.",
            423,
        )

    if not user.check_password(password):
        user.record_failed_login()
        db.session.commit()
        raise AuthError("Invalid email or password.", 401)

    if not user.is_email_verified and current_app.config.get("REQUIRE_EMAIL_VERIFICATION", True):
        raise AuthError("Please verify your email before logging in.", 403, code="email_not_verified")

    user.reset_failed_logins()
    user.last_login_at = datetime.now(timezone.utc)
    db.session.commit()

    return user, user.totp_enabled


def verify_totp(user_id: str, code: str) -> bool:
    """Validate a TOTP code. Returns True on success."""
    user = User.query.get(user_id)
    if not user or not user.totp_secret:
        return False
    totp = pyotp.TOTP(user.totp_secret)
    return totp.verify(code, valid_window=1)


def setup_totp(user_id: str) -> str:
    """Generate a TOTP secret for the user and return the otpauth URI."""
    user = User.query.get(user_id)
    if not user:
        raise AuthError("User not found.", 404)
    secret = pyotp.random_base32()
    user.totp_secret = secret
    db.session.commit()
    totp = pyotp.TOTP(secret)
    return totp.provisioning_uri(user.email, issuer_name="OrderOasis")


def enable_totp(user_id: str, code: str) -> None:
    """Confirm TOTP setup by validating first code."""
    user = User.query.get(user_id)
    if not user or not user.totp_secret:
        raise AuthError("TOTP setup not started.", 400)
    totp = pyotp.TOTP(user.totp_secret)
    if not totp.verify(code, valid_window=1):
        raise AuthError("Invalid TOTP code.", 400)
    user.totp_enabled = True
    db.session.commit()


def issue_tokens(user: User) -> dict:
    """Create JWT access + refresh tokens for a user."""
    identity = str(user.id)
    additional_claims = {"role": user.role.value, "email": user.email}
    access = create_access_token(identity=identity, additional_claims=additional_claims)
    refresh = create_refresh_token(identity=identity, additional_claims=additional_claims)
    return {"access_token": access, "refresh_token": refresh}


def blocklist_jti(jti: str, exp: int) -> None:
    """Add a JTI to Redis blocklist until its expiry."""
    try:
        from app.redis_client import get_redis
        r = get_redis()
        if r is None:
            return
        ttl = max(1, exp - int(datetime.now(timezone.utc).timestamp()))
        r.setex(f"jwt_blocklist:{jti}", ttl, "1")
    except Exception as exc:
        logger.error("Could not blocklist JWT JTI: %s", exc)


def request_password_reset(email: str) -> None:
    """
    Send a reset email if the account exists.
    Always returns without error (prevents email enumeration).
    """
    user = User.query.filter_by(email=email).first()
    from app.services.demo import is_demo_user
    if user and not user.deleted_at and not is_demo_user(user):
        token = generate_password_reset_token(
            str(user.id), password_fingerprint(user.password_hash)
        )
        try:
            send_password_reset_email(user.email, user.first_name, token)
        except Exception:
            logger.warning("Password reset email failed for %s", user.id)


def _user_for_reset_token(token: str) -> User:
    """Return the user a reset link is still valid for, or raise."""
    invalid = AuthError("Reset link is invalid or has expired.", 400)
    claimed = token_claimed_user_id(token)
    user = User.query.get(claimed) if claimed else None
    if not user or user.deleted_at:
        raise invalid
    user_id = verify_password_reset_token(token, password_fingerprint(user.password_hash))
    if user_id != str(user.id):
        raise invalid
    return user


def check_reset_token(token: str) -> None:
    """Raise AuthError unless the reset link can still be used. Changes nothing."""
    _user_for_reset_token(token)


def reset_password(token: str, new_password: str) -> None:
    """Apply a new password using a reset token. A link works once."""
    user = _user_for_reset_token(token)
    user.set_password(new_password)
    user.reset_failed_logins()
    db.session.commit()


def resend_verification(email: str) -> None:
    """
    Send a fresh verification link if the account exists and is unverified.
    Always returns quietly so the response cannot reveal which emails are registered.
    """
    user = User.query.filter_by(email=email).first()
    if user and not user.deleted_at and not user.is_email_verified:
        token = generate_email_verification_token(str(user.id))
        try:
            send_verification_email(user.email, user.first_name, token)
        except Exception:
            logger.warning("Verification email resend failed for %s", user.id)
