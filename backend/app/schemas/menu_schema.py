"""
schemas/menu_schema.py — MenuItem Validation Schemas
"""

from marshmallow import Schema, fields, validate


VALID_CATEGORIES = ["appetizer", "main_course", "dessert", "beverage", "side", "special"]


class MenuItemCreateSchema(Schema):
    """Validates POST /api/menu/ — add a menu item."""

    name          = fields.Str(required=True, validate=validate.Length(min=2, max=100))
    description   = fields.Str(required=False, validate=validate.Length(max=500))
    category      = fields.Str(required=False, validate=validate.OneOf(VALID_CATEGORIES), load_default="main_course")
    price_cents   = fields.Int(required=True, validate=validate.Range(min=1))
    image_url     = fields.Url(required=False, load_default=None)
    is_available  = fields.Bool(required=False, load_default=True)
    is_vegetarian = fields.Bool(required=False, load_default=False)
    is_vegan      = fields.Bool(required=False, load_default=False)
    is_gluten_free = fields.Bool(required=False, load_default=False)
    preparation_time_minutes = fields.Int(required=False, validate=validate.Range(min=1, max=180), load_default=15)


class MenuItemUpdateSchema(Schema):
    """Validates PATCH /api/menu/<id> — partial update."""

    name          = fields.Str(required=False, validate=validate.Length(min=2, max=100))
    description   = fields.Str(required=False, validate=validate.Length(max=500))
    category      = fields.Str(required=False, validate=validate.OneOf(VALID_CATEGORIES))
    price_cents   = fields.Int(required=False, validate=validate.Range(min=1))
    image_url     = fields.Url(required=False)
    is_available  = fields.Bool(required=False)
    is_vegetarian = fields.Bool(required=False)
    is_vegan      = fields.Bool(required=False)
    is_gluten_free = fields.Bool(required=False)
    preparation_time_minutes = fields.Int(required=False, validate=validate.Range(min=1, max=180))
