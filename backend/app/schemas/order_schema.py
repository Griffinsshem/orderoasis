"""Marshmallow schemas for order endpoints."""
from marshmallow import Schema, fields, validates, ValidationError, validates_schema


class OrderItemSchema(Schema):
    menu_item_id = fields.UUID(required=True)
    quantity = fields.Int(required=True)
    special_instructions = fields.Str(load_default="")

    @validates("quantity")
    def check_quantity(self, value):
        if not (1 <= value <= 50):
            raise ValidationError("Quantity must be between 1 and 50.")
        return value

    @validates("special_instructions")
    def check_instructions(self, value):
        if value and len(value) > 500:
            raise ValidationError("Special instructions must be under 500 characters.")
        return value[:500] if value else value


class DeliveryAddressSchema(Schema):
    street = fields.Str(required=True)
    city = fields.Str(required=True)
    state = fields.Str(load_default=None, allow_none=True)
    zip_code = fields.Str(load_default=None, allow_none=True)
    country = fields.Str(load_default="KE", allow_none=True)
    latitude = fields.Float(load_default=None, allow_none=True)
    longitude = fields.Float(load_default=None, allow_none=True)
    instructions = fields.Str(load_default="", allow_none=True)


class PlaceOrderSchema(Schema):
    restaurant_id = fields.UUID(required=True)
    items = fields.List(fields.Nested(OrderItemSchema), required=True)
    delivery_address = fields.Nested(DeliveryAddressSchema, required=True)
    payment_method = fields.Str(load_default="stripe")
    special_instructions = fields.Str(load_default="", allow_none=True)

    @validates("items")
    def check_items(self, value):
        if not value:
            raise ValidationError("Order must contain at least one item.")
        if len(value) > 30:
            raise ValidationError("Order cannot contain more than 30 different items.")
        return value


class OrderStatusUpdateSchema(Schema):
    status = fields.Str(required=True)

    ALLOWED = {
        "confirmed", "preparing", "out_for_delivery",
        "delivered", "cancelled", "refunded",
    }

    @validates("status")
    def check_status(self, value):
        if value not in self.ALLOWED:
            raise ValidationError(f"Invalid status. Must be one of: {', '.join(sorted(self.ALLOWED))}")
        return value


class ReviewCreateSchema(Schema):
    rating = fields.Int(required=True)
    comment = fields.Str(load_default="")

    @validates("rating")
    def check_rating(self, value):
        if not (1 <= value <= 5):
            raise ValidationError("Rating must be between 1 and 5.")
        return value

    @validates("comment")
    def check_comment(self, value):
        if value and len(value) > 2000:
            raise ValidationError("Comment must be under 2000 characters.")
        return value
