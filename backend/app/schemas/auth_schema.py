"""
schemas/auth_schema.py — Authentication Validation Schemas
-----------------------------------------------------------
Validates all data coming into auth endpoints (register, login, etc.)
Marshmallow raises ValidationError if any field fails — routes catch
this and return 400 Bad Request before anything touches the database.
"""

from marshmallow import Schema, fields, validate, validates, ValidationError
from app.utils.security import validate_password_strength


class RegisterSchema(Schema):
    """Validates POST /api/auth/register request body."""

    full_name = fields.Str(
        required=True,
        validate=validate.Length(min=2, max=100),
        metadata={"description": "User full name"}
    )
    email = fields.Email(
        required=True,
        validate=validate.Length(max=254)
    )
    password = fields.Str(
        required=True,
        validate=validate.Length(min=8, max=128),
        load_only=True    # Never include password in serialized output
    )
    phone_number = fields.Str(
        required=False,
        validate=validate.Length(min=10, max=20),
        load_default=None
    )
    role = fields.Str(
        required=False,
        validate=validate.OneOf(["customer", "restaurant_owner"]),
        load_default="customer"
        # Note: "admin" role cannot be self-assigned — admin creates admins
    )

    @validates("password")
    def validate_password(self, value):
        """Run strength check on top of basic length validation."""
        is_valid, message = validate_password_strength(value)
        if not is_valid:
            raise ValidationError(message)

    @validates("full_name")
    def validate_full_name(self, value):
        """Reject names with suspicious characters."""
        import re
        if re.search(r"[<>{}\[\]|]", value):
            raise ValidationError("Name contains invalid characters.")


class LoginSchema(Schema):
    """Validates POST /api/auth/login request body."""

    email    = fields.Email(required=True)
    password = fields.Str(required=True, validate=validate.Length(min=1, max=128), load_only=True)
    totp_code = fields.Str(
        required=False,
        validate=validate.Length(equal=6),
        load_default=None,
        metadata={"description": "6-digit 2FA code if 2FA is enabled"}
    )


class RefreshSchema(Schema):
    """Validates POST /api/auth/refresh — body is empty, JWT in cookie."""
    pass


class PasswordChangeSchema(Schema):
    """Validates POST /api/auth/change-password."""

    current_password = fields.Str(required=True, load_only=True)
    new_password     = fields.Str(required=True, validate=validate.Length(min=8, max=128), load_only=True)

    @validates("new_password")
    def validate_new_password(self, value):
        is_valid, message = validate_password_strength(value)
        if not is_valid:
            raise ValidationError(message)


class PasswordResetRequestSchema(Schema):
    """Validates POST /api/auth/forgot-password."""
    email = fields.Email(required=True)


class PasswordResetSchema(Schema):
    """Validates POST /api/auth/reset-password."""
    token       = fields.Str(required=True)
    new_password = fields.Str(required=True, validate=validate.Length(min=8, max=128), load_only=True)

    @validates("new_password")
    def validate_new_password(self, value):
        is_valid, message = validate_password_strength(value)
        if not is_valid:
            raise ValidationError(message)


class Enable2FASchema(Schema):
    """Validates POST /api/auth/2fa/verify — confirm TOTP code to enable 2FA."""
    totp_code = fields.Str(required=True, validate=validate.Length(equal=6))
