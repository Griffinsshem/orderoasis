"""
Reusable field validators used by Marshmallow schemas and service layer.
"""
import re
from marshmallow import ValidationError

from .security import is_valid_email, is_strong_password, sanitize_string


def validate_email(value: str) -> str:
    normalized = value.strip().lower()
    if not is_valid_email(normalized):
        raise ValidationError("Enter a valid email address.")
    return normalized


def validate_password(value: str) -> str:
    if not is_strong_password(value):
        raise ValidationError(
            "Password must be at least 12 characters and include uppercase, "
            "lowercase, a number, and a special character."
        )
    return value


def validate_phone(value: str) -> str:
    """E.164-ish: +254712345678 or plain digits (7-15)."""
    cleaned = re.sub(r"[\s\-\(\)]", "", value)
    if not re.match(r"^\+?\d{7,15}$", cleaned):
        raise ValidationError("Enter a valid phone number.")
    return cleaned


def validate_non_empty_string(value: str, max_len: int = 500) -> str:
    cleaned = sanitize_string(value, max_length=max_len)
    if not cleaned:
        raise ValidationError("This field may not be blank.")
    return cleaned


def validate_latitude(value: float) -> float:
    if not (-90 <= value <= 90):
        raise ValidationError("Latitude must be between -90 and 90.")
    return value


def validate_longitude(value: float) -> float:
    if not (-180 <= value <= 180):
        raise ValidationError("Longitude must be between -180 and 180.")
    return value


def validate_rating(value: int) -> int:
    if not (1 <= value <= 5):
        raise ValidationError("Rating must be between 1 and 5.")
    return value


def validate_totp_code(value: str) -> str:
    if not re.match(r"^\d{6}$", value.strip()):
        raise ValidationError("TOTP code must be 6 digits.")
    return value.strip()
