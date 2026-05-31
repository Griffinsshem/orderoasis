"""
schemas/restaurant_schema.py — Restaurant Validation Schemas
"""

from marshmallow import Schema, fields, validate


class RestaurantCreateSchema(Schema):
    """Validates POST /api/restaurants/ — create a new restaurant."""

    name           = fields.Str(required=True, validate=validate.Length(min=2, max=100))
    description    = fields.Str(required=False, validate=validate.Length(max=1000))
    phone_number   = fields.Str(required=False, validate=validate.Length(max=20))
    email          = fields.Email(required=False)
    address_line1  = fields.Str(required=True, validate=validate.Length(min=5, max=255))
    address_line2  = fields.Str(required=False, validate=validate.Length(max=255))
    city           = fields.Str(required=True, validate=validate.Length(min=2, max=100))
    country        = fields.Str(required=False, validate=validate.Length(max=100), load_default="Kenya")
    cuisine_type   = fields.Str(required=False, validate=validate.Length(max=100))
    minimum_order_cents  = fields.Int(required=False, validate=validate.Range(min=0), load_default=0)
    delivery_fee_cents   = fields.Int(required=False, validate=validate.Range(min=0), load_default=0)
    estimated_delivery_minutes = fields.Int(required=False, validate=validate.Range(min=5, max=180), load_default=30)


class RestaurantUpdateSchema(Schema):
    """Validates PATCH /api/restaurants/<id> — partial update."""

    name           = fields.Str(required=False, validate=validate.Length(min=2, max=100))
    description    = fields.Str(required=False, validate=validate.Length(max=1000))
    phone_number   = fields.Str(required=False, validate=validate.Length(max=20))
    email          = fields.Email(required=False)
    address_line1  = fields.Str(required=False, validate=validate.Length(min=5, max=255))
    address_line2  = fields.Str(required=False, validate=validate.Length(max=255))
    city           = fields.Str(required=False, validate=validate.Length(min=2, max=100))
    cuisine_type   = fields.Str(required=False, validate=validate.Length(max=100))
    minimum_order_cents  = fields.Int(required=False, validate=validate.Range(min=0))
    delivery_fee_cents   = fields.Int(required=False, validate=validate.Range(min=0))
    estimated_delivery_minutes = fields.Int(required=False, validate=validate.Range(min=5, max=180))
    is_open        = fields.Bool(required=False)


class RestaurantResponseSchema(Schema):
    """Serializes Restaurant model → API response."""

    id             = fields.Int(dump_only=True)
    name           = fields.Str(dump_only=True)
    description    = fields.Str(dump_only=True)
    phone_number   = fields.Str(dump_only=True)
    email          = fields.Str(dump_only=True)
    address_line1  = fields.Str(dump_only=True)
    city           = fields.Str(dump_only=True)
    country        = fields.Str(dump_only=True)
    cuisine_type   = fields.Str(dump_only=True)
    logo_url       = fields.Str(dump_only=True)
    cover_image_url = fields.Str(dump_only=True)
    minimum_order  = fields.Float(dump_only=True)
    delivery_fee   = fields.Float(dump_only=True)
    estimated_delivery_minutes = fields.Int(dump_only=True)
    is_active      = fields.Bool(dump_only=True)
    is_open        = fields.Bool(dump_only=True)
    is_approved    = fields.Bool(dump_only=True)
    average_rating = fields.Float(dump_only=True)
    total_reviews  = fields.Int(dump_only=True)
    created_at     = fields.DateTime(dump_only=True)
