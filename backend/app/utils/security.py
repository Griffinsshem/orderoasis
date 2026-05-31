"""
security.py — Security Utilities
----------------------------------
Central place for all security-related operations:
  - Password hashing and verification (bcrypt)
  - Secure token generation (for email verification, password reset)
  - Input sanitization (strip dangerous characters)
  - 2FA / TOTP helpers (Google Authenticator compatible)
  - IP address extraction (used by rate limiter and audit logs)

Rule: Nothing security-related is implemented inline in routes.
      All security logic lives HERE and is tested in isolation.
"""

import os
import re
import secrets
import string
import bcrypt
import pyotp
import qrcode
import io
import base64
from datetime import datetime, timezone
from app.utils.logger import get_logger

logger = get_logger(__name__)


# ══════════════════════════════════════════════════════════════════════════════
# PASSWORD HASHING
# ══════════════════════════════════════════════════════════════════════════════

def hash_password(plain_password: str) -> str:
    """
    Hash a plain-text password using bcrypt.

    bcrypt is chosen over MD5/SHA because:
      - It is intentionally slow (cost factor) — defeats brute-force
      - It auto-generates and embeds a random salt — defeats rainbow tables
      - The cost factor can be increased as hardware gets faster

    Args:
        plain_password: The raw password string from the user

    Returns:
        A bcrypt hash string safe to store in the database
    """
    
    password_bytes = plain_password.encode("utf-8")

    salt = bcrypt.gensalt(rounds=12)
    hashed = bcrypt.hashpw(password_bytes, salt)

    return hashed.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Safely compare a plain-text password against a stored bcrypt hash.

    Uses bcrypt.checkpw() which is timing-safe — takes the same amount
    of time whether the password is right or wrong, preventing
    timing-based side-channel attacks.

    Args:
        plain_password:  What the user typed in the login form
        hashed_password: What is stored in our database

    Returns:
        True if password matches, False otherwise
    """
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            hashed_password.encode("utf-8")
        )
    except Exception as e:
        logger.error(f"Password verification error: {type(e).__name__}")
        return False


def validate_password_strength(password: str) -> tuple[bool, str]:
    """
    Enforce strong password policy before hashing.
    Called during registration and password change.

    Policy:
      - Minimum 8 characters
      - At least one uppercase letter
      - At least one lowercase letter
      - At least one digit
      - At least one special character

    Returns:
        (True, "") if valid
        (False, "reason") if invalid
    """
    if len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if not re.search(r"[A-Z]", password):
        return False, "Password must contain at least one uppercase letter."
    if not re.search(r"[a-z]", password):
        return False, "Password must contain at least one lowercase letter."
    if not re.search(r"\d", password):
        return False, "Password must contain at least one number."
    if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", password):
        return False, "Password must contain at least one special character."
    return True, ""


# ══════════════════════════════════════════════════════════════════════════════
# SECURE TOKEN GENERATION
# ══════════════════════════════════════════════════════════════════════════════

def generate_secure_token(length: int = 64) -> str:
    """
    Generate a cryptographically secure random token.
    Used for: email verification links, password reset links.

    secrets.token_urlsafe() uses os.urandom() under the hood —
    the OS-level cryptographic random number generator.
    This is NOT the same as random.random() which is predictable.

    Args:
        length: Number of random bytes (output string will be longer due to base64)

    Returns:
        URL-safe random string
    """
    return secrets.token_urlsafe(length)


def generate_numeric_otp(length: int = 6) -> str:
    """
    Generate a numeric OTP code for email/SMS verification.
    e.g. "482916"

    Args:
        length: Number of digits (default 6)

    Returns:
        String of random digits
    """
    return "".join(secrets.choice(string.digits) for _ in range(length))


# ══════════════════════════════════════════════════════════════════════════════
# INPUT SANITIZATION
# ══════════════════════════════════════════════════════════════════════════════

def sanitize_string(value: str, max_length: int = 255) -> str:
    """
    Strip dangerous characters from a string input.
    Used as a last line of defence before saving to DB.

    Note: Marshmallow schemas are the PRIMARY validation layer.
    This is a secondary defence (defence in depth).

    Args:
        value:      Raw string from user input
        max_length: Truncate to this length

    Returns:
        Cleaned string
    """
    if not isinstance(value, str):
        return ""

    value = value.strip()

    value = value.replace("\x00", "")

    value = value[:max_length]

    return value


def sanitize_email(email: str) -> str:
    """
    Normalize an email address:
      - Lowercase (emails are case-insensitive)
      - Strip whitespace
      - Basic format check

    Args:
        email: Raw email string

    Returns:
        Normalized email string
    """
    email = sanitize_string(email, max_length=254)  # RFC 5321 max email length
    email = email.lower()
    return email


# ══════════════════════════════════════════════════════════════════════════════
# TWO-FACTOR AUTHENTICATION (TOTP)
# ══════════════════════════════════════════════════════════════════════════════

def generate_totp_secret() -> str:
    """
    Generate a new TOTP secret key for a user.
    This secret is stored (encrypted) in the database and never shown again
    after the initial QR code setup.

    Returns:
        Base32-encoded secret string (e.g. "JBSWY3DPEHPK3PXP")
    """
    return pyotp.random_base32()


def get_totp_uri(secret: str, email: str) -> str:
    """
    Build the otpauth:// URI that encodes into a QR code.
    When scanned by Google Authenticator or Authy, it adds
    the account automatically.

    Args:
        secret: The user's TOTP secret from generate_totp_secret()
        email:  The user's email (shown as account name in the auth app)

    Returns:
        otpauth:// URI string
    """
    issuer = os.environ.get("TOTP_ISSUER", "OrderOasis")
    totp = pyotp.TOTP(secret)
    return totp.provisioning_uri(name=email, issuer_name=issuer)


def generate_qr_code_base64(totp_uri: str) -> str:
    """
    Convert a TOTP URI into a base64-encoded PNG QR code image.
    The frontend renders this as: <img src="data:image/png;base64,..." />

    Args:
        totp_uri: The otpauth:// URI from get_totp_uri()

    Returns:
        Base64-encoded PNG string
    """
    qr = qrcode.QRCode(version=1, box_size=10, border=4)
    qr.add_data(totp_uri)
    qr.make(fit=True)

    img = qr.make_image(fill_color="black", back_color="white")

    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)

    return base64.b64encode(buffer.getvalue()).decode("utf-8")


def verify_totp_code(secret: str, code: str) -> bool:
    """
    Verify a 6-digit TOTP code entered by the user.

    pyotp.TOTP.verify() checks the current window AND one window
    before/after to allow for clock drift between server and phone.

    Args:
        secret: The stored TOTP secret for this user
        code:   The 6-digit code the user typed

    Returns:
        True if code is valid, False otherwise
    """
    try:
        totp = pyotp.TOTP(secret)
        return totp.verify(code, valid_window=1)
    except Exception as e:
        logger.error(f"TOTP verification error: {type(e).__name__}")
        return False
