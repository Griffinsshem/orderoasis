"""
schemas/user_schema.py — User Validation Schemas
"""

from marshmallow import Schema, fields, validate


class UserProfileSchema(Schema):
    """Serializes User model → API response. Read-only fields included."""

    id               = fields.Int(dump_only=True)
    email            = fields.Email(dump_only=True)
    full_name        = fields.Str(dump_only=True)
    phone_number     = fields.Str(dump_only=True)
    role             = fields.Str(dump_only=True)
    is_active        = fields.Bool(dump_only=True)
    is_email_verified = fields.Bool(dump_only=True)
    is_2fa_enabled   = fields.Bool(dump_only=True)
    last_login_at    = fields.DateTime(dump_only=True)
    created_at       = fields.DateTime(dump_only=True)


class UserUpdateSchema(Schema):
    """Validates PATCH /api/users/me — only these fields can be updated."""

    full_name    = fields.Str(required=False, validate=validate.Length(min=2, max=100))
    phone_number = fields.Str(required=False, validate=validate.Length(min=10, max=20))


class AdminUserUpdateSchema(Schema):
    """Validates admin updating any user — allows role and status changes."""

    role      = fields.Str(required=False, validate=validate.OneOf(["customer", "restaurant_owner", "admin"]))
    is_active = fields.Bool(required=False)
