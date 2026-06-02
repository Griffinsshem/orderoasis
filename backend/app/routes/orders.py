"""
routes/orders.py — Order Management Endpoints
----------------------------------------------
Customers: place orders, view their orders, cancel
Restaurant owners: view incoming orders, update status
Admins: view all orders
"""

from datetime import datetime, timezone, timedelta
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from marshmallow import ValidationError
from app.extensions import db
from app.models.user import UserRole
from app.models.restaurant import Restaurant
from app.models.menu import MenuItem
from app.models.order import Order, OrderItem, OrderStatus
from app.schemas.order_schema import OrderCreateSchema, OrderStatusUpdateSchema
from app.middleware.auth_middleware import require_role, require_verified_email, get_current_user
from app.utils.logger import get_logger, log_audit_event

logger = get_logger(__name__)
orders_bp = Blueprint("orders", __name__)
create_schema = OrderCreateSchema()
status_schema = OrderStatusUpdateSchema()


def generate_order_number() -> str:
    """
    Generate a unique human-readable order number.
    Format: OO-YYYYMMDD-XXXX (e.g. OO-20240115-0042)
    OO = OrderOasis prefix
    """
    from datetime import datetime
    import random
    date_str = datetime.now(timezone.utc).strftime("%Y%m%d")
    suffix = str(random.randint(1000, 9999))
    return f"OO-{date_str}-{suffix}"



@orders_bp.route("/", methods=["POST"])
@jwt_required()
@require_verified_email()
def place_order():
    """
    POST /api/orders/
    Customer places a new order.
    Validates: restaurant exists + open, items belong to restaurant,
    calculates total server-side (never trust client-sent prices).
    """
    try:
        data = create_schema.load(request.get_json() or {})
    except ValidationError as e:
        return jsonify({"error": "validation_error", "messages": e.messages}), 400

    user = get_current_user()
    restaurant = Restaurant.query.filter_by(
        id=data["restaurant_id"], is_active=True, is_approved=True
    ).first()

    if not restaurant:
        return jsonify({"error": "not_found", "message": "Restaurant not found."}), 404

    if not restaurant.is_open:
        return jsonify({"error": "restaurant_closed", "message": "This restaurant is currently closed."}), 400


    order_items = []
    subtotal_cents = 0

    for item_data in data["items"]:
        menu_item = MenuItem.query.filter_by(
            id=item_data["menu_item_id"],
            restaurant_id=restaurant.id,
            is_available=True
        ).first()

        if not menu_item:
            return jsonify({
                "error": "invalid_item",
                "message": f"Menu item {item_data['menu_item_id']} not found or unavailable."
            }), 400

        quantity = item_data["quantity"]
        line_total = menu_item.price_cents * quantity
        subtotal_cents += line_total

        order_item = OrderItem()
        order_item.menu_item_id = menu_item.id
        order_item.item_name = menu_item.name           
        order_item.item_price_cents = menu_item.price_cents  
        order_item.quantity = quantity
        order_item.special_instructions = item_data.get("special_instructions")
        order_items.append(order_item)

    if subtotal_cents < restaurant.minimum_order_cents:
        return jsonify({
            "error": "below_minimum",
            "message": f"Minimum order is KES {restaurant.minimum_order}. Your subtotal is KES {subtotal_cents/100}."
        }), 400

    delivery_fee_cents = restaurant.delivery_fee_cents
    total_cents = subtotal_cents + delivery_fee_cents

    order = Order()
    order.user_id = user.id
    order.restaurant_id = restaurant.id
    order.order_number = generate_order_number()
    order.status = OrderStatus.PENDING
    order.subtotal_cents = subtotal_cents
    order.delivery_fee_cents = delivery_fee_cents
    order.total_cents = total_cents
    order.delivery_address = data["delivery_address"]
    order.delivery_city = data["delivery_city"]
    order.delivery_notes = data.get("delivery_notes")
    order.payment_method = data.get("payment_method", "stripe")
    order.estimated_delivery_at = datetime.now(timezone.utc) + timedelta(
        minutes=restaurant.estimated_delivery_minutes
    )

    db.session.add(order)
    db.session.flush() 

    for item in order_items:
        item.order_id = order.id
        db.session.add(item)

    db.session.commit()

    log_audit_event("order.created", user_id=user.id, details={
        "order_id": order.id,
        "order_number": order.order_number,
        "total": order.total
    })

    return jsonify({
        "message": "Order placed successfully.",
        "order": order.to_dict()
    }), 201



@orders_bp.route("/my", methods=["GET"])
@jwt_required()
def get_my_orders():
    """
    GET /api/orders/my
    Customer views their own order history.
    Supports: ?status=pending&page=1
    """
    user = get_current_user()
    page     = request.args.get("page", 1, type=int)
    per_page = min(request.args.get("per_page", 10, type=int), 50)
    status   = request.args.get("status")

    query = Order.query.filter_by(user_id=user.id)
    if status:
        query = query.filter_by(status=status)

    pagination = query.order_by(Order.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    return jsonify({
        "orders": [o.to_dict() for o in pagination.items],
        "total": pagination.total,
        "pages": pagination.pages,
        "current_page": page,
    }), 200



@orders_bp.route("/<int:order_id>", methods=["GET"])
@jwt_required()
def get_order(order_id: int):
    """
    GET /api/orders/<id>
    Customer can view their own order.
    Restaurant owner can view orders for their restaurant.
    Admin can view any order.
    """
    order = Order.query.get(order_id)
    if not order:
        return jsonify({"error": "not_found", "message": "Order not found."}), 404

    user = get_current_user()

    restaurant = Restaurant.query.get(order.restaurant_id)
    is_owner = restaurant and restaurant.owner_id == user.id

    if not user.is_admin and order.user_id != user.id and not is_owner:
        return jsonify({"error": "forbidden", "message": "Access denied."}), 403

    return jsonify({"order": order.to_dict()}), 200



@orders_bp.route("/<int:order_id>/cancel", methods=["POST"])
@jwt_required()
def cancel_order(order_id: int):
    """
    POST /api/orders/<id>/cancel
    Customer can cancel only if status is pending or confirmed.
    """
    order = Order.query.get(order_id)
    if not order:
        return jsonify({"error": "not_found", "message": "Order not found."}), 404

    user = get_current_user()
    if order.user_id != user.id and not user.is_admin:
        return jsonify({"error": "forbidden", "message": "Access denied."}), 403

    if not order.can_cancel():
        return jsonify({
            "error": "cannot_cancel",
            "message": f"Order cannot be cancelled at status: {order.status}."
        }), 400

    order.status = OrderStatus.CANCELLED
    db.session.commit()

    log_audit_event("order.cancelled", user_id=user.id, details={"order_id": order.id})
    return jsonify({"message": "Order cancelled successfully."}), 200



@orders_bp.route("/restaurant/<int:restaurant_id>", methods=["GET"])
@jwt_required()
@require_role(UserRole.RESTAURANT_OWNER, UserRole.ADMIN)
def get_restaurant_orders(restaurant_id: int):
    """
    GET /api/orders/restaurant/<id>
    Restaurant owner views all orders for their restaurant.
    Supports: ?status=pending&page=1
    """
    user = get_current_user()
    restaurant = Restaurant.query.get(restaurant_id)

    if not restaurant:
        return jsonify({"error": "not_found", "message": "Restaurant not found."}), 404

    if not user.is_admin and restaurant.owner_id != user.id:
        return jsonify({"error": "forbidden", "message": "Access denied."}), 403

    page     = request.args.get("page", 1, type=int)
    per_page = min(request.args.get("per_page", 20, type=int), 100)
    status   = request.args.get("status")

    query = Order.query.filter_by(restaurant_id=restaurant_id)
    if status:
        query = query.filter_by(status=status)

    pagination = query.order_by(Order.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    return jsonify({
        "orders": [o.to_dict() for o in pagination.items],
        "total": pagination.total,
        "pages": pagination.pages,
        "current_page": page,
    }), 200



@orders_bp.route("/<int:order_id>/status", methods=["PATCH"])
@jwt_required()
@require_role(UserRole.RESTAURANT_OWNER, UserRole.ADMIN)
def update_order_status(order_id: int):
    """
    PATCH /api/orders/<id>/status
    Restaurant owner advances the order through the status machine.
    """
    try:
        data = status_schema.load(request.get_json() or {})
    except ValidationError as e:
        return jsonify({"error": "validation_error", "messages": e.messages}), 400

    order = Order.query.get(order_id)
    if not order:
        return jsonify({"error": "not_found", "message": "Order not found."}), 404

    user = get_current_user()
    restaurant = Restaurant.query.get(order.restaurant_id)

    if not user.is_admin and restaurant.owner_id != user.id:
        return jsonify({"error": "forbidden", "message": "Access denied."}), 403

    if order.status in OrderStatus.TERMINAL:
        return jsonify({
            "error": "terminal_status",
            "message": f"Order is already {order.status} and cannot be updated."
        }), 400

    order.status = data["status"]

    if data["status"] == OrderStatus.DELIVERED:
        order.delivered_at = datetime.now(timezone.utc)

    db.session.commit()

    log_audit_event("order.status_updated", user_id=user.id, details={
        "order_id": order.id, "new_status": data["status"]
    })

    return jsonify({"message": f"Order status updated to {data['status']}.", "order": order.to_dict()}), 200
