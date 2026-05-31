"""
schemas/order_schema.py — Order Validation Schemas
"""

from marshmallow import Schema, fields, validate, validates, ValidationError


class OrderItemInputSchema(Schema):
    """One line item in a new order request."""

    menu_item_id = fields.Int(required=True, validate=validate.Range(min=1))
    quantity     = fields.Int(required=True, validate=validate.Range(min=1, max=50))
    special_instructions = fields.Str(required=False, validate=validate.Length(max=300), load_default=None)


class OrderCreateSchema(Schema):
    """Validates POST /api/orders/ — place a new order."""

    restaurant_id    = fields.Int(required=True, validate=validate.Range(min=1))
    items            = fields.List(fields.Nested(OrderItemInputSchema), required=True, validate=validate.Length(min=1))
    delivery_address = fields.Str(required=True, validate=validate.Length(min=5, max=255))
    delivery_city    = fields.Str(required=True, validate=validate.Length(min=2, max=100))
    delivery_notes   = fields.Str(required=False, validate=validate.Length(max=300), load_default=None)
    payment_method   = fields.Str(required=False, validate=validate.OneOf(["stripe", "mpesa"]), load_default="stripe")

    @validates("items")
    def validate_items(self, value):
        if not value:
            raise ValidationError("Order must contain at least one item.")


class OrderStatusUpdateSchema(Schema):
    """Validates PATCH /api/orders/<id>/status — restaurant/admin updates status."""

    status = fields.Str(
        required=True,
        validate=validate.OneOf([
            "confirmed", "preparing", "ready", "on_the_way", "delivered", "cancelled"
        ])
    )
