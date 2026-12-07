"""Marshmallow schemas for restaurant and menu endpoints."""
from marshmallow import Schema, fields, validates, ValidationError

from app.utils.validators import (
    validate_non_empty_string,
    validate_latitude,
    validate_longitude,
)


class RestaurantCreateSchema(Schema):
    name = fields.Str(required=True)
    description = fields.Str(load_default="")
    address = fields.Str(required=True)
    city = fields.Str(required=True)
    phone = fields.Str(load_default=None)
    email = fields.Email(load_default=None)
    latitude = fields.Float(load_default=None)
    longitude = fields.Float(load_default=None)
    delivery_radius_km = fields.Float(load_default=5.0)
    minimum_order_amount = fields.Decimal(load_default=0, places=2, as_string=True)
    delivery_fee = fields.Decimal(load_default=0, places=2, as_string=True)
    estimated_delivery_time = fields.Int(load_default=30)  # minutes
    opening_hours = fields.Dict(keys=fields.Str(), values=fields.Raw(), load_default=None)
    cuisine_type = fields.Str(load_default=None)

    @validates("name")
    def check_name(self, value):
        return validate_non_empty_string(value, max_len=200)

    @validates("address")
    def check_address(self, value):
        return validate_non_empty_string(value, max_len=300)

    @validates("city")
    def check_city(self, value):
        return validate_non_empty_string(value, max_len=100)

    @validates("latitude")
    def check_lat(self, value):
        if value is not None:
            return validate_latitude(value)
        return value

    @validates("longitude")
    def check_lng(self, value):
        if value is not None:
            return validate_longitude(value)
        return value

    @validates("delivery_radius_km")
    def check_radius(self, value):
        if value is not None and not (0 < value <= 100):
            raise ValidationError("Delivery radius must be between 0 and 100 km.")
        return value

    @validates("estimated_delivery_time")
    def check_eta(self, value):
        if value is not None and not (5 <= value <= 180):
            raise ValidationError("Estimated delivery time must be between 5 and 180 minutes.")
        return value


class RestaurantUpdateSchema(RestaurantCreateSchema):
    name = fields.Str(load_default=None)
    address = fields.Str(load_default=None)
    city = fields.Str(load_default=None)


class MenuItemCreateSchema(Schema):
    name = fields.Str(required=True)
    description = fields.Str(load_default="")
    price = fields.Decimal(required=True, places=2, as_string=True)
    category = fields.Str(load_default=None)
    image_url = fields.Url(load_default=None)
    is_vegetarian = fields.Bool(load_default=False)
    is_vegan = fields.Bool(load_default=False)
    is_gluten_free = fields.Bool(load_default=False)
    spice_level = fields.Int(load_default=0)
    is_featured = fields.Bool(load_default=False)
    is_available = fields.Bool(load_default=True)
    preparation_time = fields.Int(load_default=15)  # minutes

    @validates("name")
    def check_name(self, value):
        return validate_non_empty_string(value, max_len=200)

    @validates("price")
    def check_price(self, value):
        if value is not None and float(value) <= 0:
            raise ValidationError("Price must be greater than 0.")
        return value

    @validates("spice_level")
    def check_spice(self, value):
        if value is not None and not (0 <= value <= 5):
            raise ValidationError("Spice level must be between 0 and 5.")
        return value


class MenuItemUpdateSchema(MenuItemCreateSchema):
    name = fields.Str(load_default=None)
    price = fields.Decimal(load_default=None, places=2, as_string=True)
