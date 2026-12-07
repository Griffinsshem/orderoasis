"""
Marshmallow schemas for authentication endpoints.
All inputs are stripped and validated before they reach the service layer.
"""
from marshmallow import Schema, fields, validates, validates_schema, ValidationError, post_load

from app.utils.validators import (
    validate_email,
    validate_password,
    validate_phone,
    validate_non_empty_string,
    validate_totp_code,
)
from app.utils.security import sanitize_string


class RegisterSchema(Schema):
    email = fields.Email(required=True, load_default=None)
    password = fields.Str(required=True, load_default=None, load_only=True)
    password_confirm = fields.Str(required=True, load_default=None, load_only=True)
    first_name = fields.Str(required=True, load_default=None)
    last_name = fields.Str(required=True, load_default=None)
    phone = fields.Str(load_default=None)

    @validates("email")
    def check_email(self, value):
        return validate_email(value)

    @validates("password")
    def check_password(self, value):
        return validate_password(value)

    @validates("first_name")
    def check_first_name(self, value):
        return validate_non_empty_string(value, max_len=50)

    @validates("last_name")
    def check_last_name(self, value):
        return validate_non_empty_string(value, max_len=50)

    @validates("phone")
    def check_phone(self, value):
        if value:
            return validate_phone(value)
        return value

    @validates_schema
    def passwords_match(self, data, **kwargs):
        if data.get("password") != data.get("password_confirm"):
            raise ValidationError("Passwords do not match.", field_name="password_confirm")


class LoginSchema(Schema):
    email = fields.Email(required=True)
    password = fields.Str(required=True, load_only=True)

    @validates("email")
    def check_email(self, value):
        return validate_email(value)


class TOTPVerifySchema(Schema):
    code = fields.Str(required=True)

    @validates("code")
    def check_code(self, value):
        return validate_totp_code(value)


class PasswordChangeSchema(Schema):
    current_password = fields.Str(required=True, load_only=True)
    new_password = fields.Str(required=True, load_only=True)
    new_password_confirm = fields.Str(required=True, load_only=True)

    @validates("new_password")
    def check_new_password(self, value):
        return validate_password(value)

    @validates_schema
    def passwords_match(self, data, **kwargs):
        if data.get("new_password") != data.get("new_password_confirm"):
            raise ValidationError(
                "New passwords do not match.", field_name="new_password_confirm"
            )


class PasswordResetRequestSchema(Schema):
    email = fields.Email(required=True)

    @validates("email")
    def check_email(self, value):
        return validate_email(value)


class PasswordResetSchema(Schema):
    token = fields.Str(required=True)
    new_password = fields.Str(required=True, load_only=True)
    new_password_confirm = fields.Str(required=True, load_only=True)

    @validates("new_password")
    def check_new_password(self, value):
        return validate_password(value)

    @validates_schema
    def passwords_match(self, data, **kwargs):
        if data.get("new_password") != data.get("new_password_confirm"):
            raise ValidationError(
                "Passwords do not match.", field_name="new_password_confirm"
            )
