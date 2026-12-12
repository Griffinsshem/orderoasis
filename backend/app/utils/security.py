"""
Security utilities:
- HMAC-SHA256 signed tokens (email verify / password reset)
- JWT blocklist check via Redis
- Input sanitization
"""
import hashlib
import uuid
import hmac
import os
import re
import time
import logging
from typing import Optional

import bleach

logger = logging.getLogger(__name__)

# Allowed HTML tags for user-visible rich text (menu descriptions, etc.)
_ALLOWED_TAGS: list[str] = []  # Strip all HTML from API inputs
_ALLOWED_ATTRS: dict = {}


def sanitize_string(value: str, max_length: int = 1000) -> str:
    """Strip all HTML tags and limit length."""
    cleaned = bleach.clean(value, tags=_ALLOWED_TAGS, attributes=_ALLOWED_ATTRS, strip=True)
    return cleaned[:max_length].strip()


def _get_hmac_key() -> bytes:
    key = os.environ.get("SECRET_KEY", "")
    if not key:
        raise RuntimeError("SECRET_KEY must be set before generating tokens")
    return key.encode("utf-8")


def _build_token(user_id: str, purpose: str, ttl: int) -> str:
    """Format: timestamp.user_id.purpose.hmac_hex"""
    timestamp = str(int(time.time()))
    payload = f"{timestamp}.{user_id}.{purpose}"
    sig = hmac.new(_get_hmac_key(), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{payload}.{sig}"


def _verify_token(token: str, purpose: str, ttl: int) -> Optional[str]:
    """
    Returns user_id if token is valid and not expired; None otherwise.
    Uses constant-time comparison to prevent timing attacks.
    """
    try:
        parts = token.split(".", 3)
        if len(parts) != 4:
            return None
        timestamp_str, user_id, tok_purpose, provided_sig = parts
    except Exception:
        return None

    if tok_purpose != purpose:
        return None

    # Check expiry
    try:
        issued_at = int(timestamp_str)
    except ValueError:
        return None
    if time.time() - issued_at > ttl:
        return None

    # Verify signature (constant-time)
    payload = f"{timestamp_str}.{user_id}.{tok_purpose}"
    expected_sig = hmac.new(_get_hmac_key(), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected_sig, provided_sig):
        return None

    return user_id


def generate_email_verification_token(user_id: str) -> str:
    return _build_token(user_id, "email_verify", ttl=86400)


def verify_email_token(token: str) -> Optional[str]:
    return _verify_token(token, "email_verify", ttl=86400)


def password_fingerprint(password_hash: str) -> str:
    """Short, non-reversible marker of the *current* password."""
    return hashlib.sha256(password_hash.encode("utf-8")).hexdigest()[:16]


def generate_password_reset_token(user_id: str, fingerprint: str = "") -> str:
    # The fingerprint of the current password is baked into the signed purpose, so
    # the link stops working the moment the password changes (single use).
    return _build_token(user_id, f"password_reset:{fingerprint}", ttl=3600)


def token_claimed_user_id(token: str) -> Optional[str]:
    """The user id a token *claims* to be for. Unverified: use only to look the user up."""
    parts = token.split(".", 3)
    if len(parts) != 4:
        return None
    try:
        return str(uuid.UUID(parts[1]))  # reject anything that is not a UUID before it reaches the database
    except ValueError:
        return None


def verify_password_reset_token(token: str, fingerprint: str = "") -> Optional[str]:
    return _verify_token(token, f"password_reset:{fingerprint}", ttl=3600)


def check_jwt_blocklist(jwt_header: dict, jwt_payload: dict) -> None:
    """
    Plugs into Flask-JWT-Extended's token_in_blocklist_loader.
    Checks Redis for revoked JTIs.
    """
    import redis as redis_lib
    from app.redis_client import get_redis

    jti = jwt_payload.get("jti")
    if not jti:
        return

    r = get_redis()
    if r is None:
        return  # no Redis configured: logout cannot revoke tokens, they expire naturally

    try:
        blocked = r.get(f"jwt_blocklist:{jti}")
    except redis_lib.RedisError as exc:
        # Log but don't block requests when Redis is unavailable
        logger.error("Redis blocklist check failed: %s", exc)
        return
    if blocked:
        from flask_jwt_extended.exceptions import RevokedTokenError
        raise RevokedTokenError("Token has been revoked", jwt_header, jwt_payload)


def is_valid_email(email: str) -> bool:
    pattern = r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$"
    return bool(re.match(pattern, email)) and len(email) <= 255


def is_strong_password(password: str) -> bool:
    """Minimum: 12 chars, uppercase, lowercase, digit, special char."""
    if len(password) < 12:
        return False
    if not re.search(r"[A-Z]", password):
        return False
    if not re.search(r"[a-z]", password):
        return False
    if not re.search(r"\d", password):
        return False
    if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", password):
        return False
    return True
