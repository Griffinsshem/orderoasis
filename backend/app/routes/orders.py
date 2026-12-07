"""
Orders blueprint — place order, list orders, update status, leave review.
"""
import logging
from flask import Blueprint, request, jsonify
from flask_jwt_extended import get_jwt_identity, get_jwt
from marshmallow import ValidationError

from app.extensions import db
from app.models.order import Order, OrderStatus, VALID_TRANSITIONS
from app.models.review import Review
from app.schemas import PlaceOrderSchema, OrderStatusUpdateSchema, ReviewCreateSchema
from app.services import OrderError, place_order, transition_order_status
from app.middleware import jwt_required_cookie, roles_required, api_limit

orders_bp = Blueprint("orders", __name__, url_prefix="/api/v1/orders")
logger = logging.getLogger(__name__)


@orders_bp.post("/")
@jwt_required_cookie
@api_limit
def create_order():
    schema = PlaceOrderSchema()
    try:
        data = schema.load(request.get_json(silent=True) or {})
    except ValidationError as err:
        return jsonify({"errors": err.messages}), 422

    customer_id = get_jwt_identity()
    try:
        order = place_order(
            customer_id=customer_id,
            restaurant_id=str(data["restaurant_id"]),
            items_data=[
                {
                    "menu_item_id": str(item["menu_item_id"]),
                    "quantity": item["quantity"],
                    "special_instructions": item.get("special_instructions", ""),
                }
                for item in data["items"]
            ],
            delivery_address=data["delivery_address"],
            special_instructions=data.get("special_instructions", ""),
        )
    except OrderError as exc:
        return jsonify({"error": str(exc)}), exc.status_code

    return jsonify(_order_detail(order)), 201


@orders_bp.get("/")
@jwt_required_cookie
@api_limit
def list_orders():
    """List the authenticated customer's orders (most recent first)."""
    user_id = get_jwt_identity()
    claims = get_jwt()
    page = request.args.get("page", 1, type=int)
    per_page = min(request.args.get("per_page", 20, type=int), 50)

    query = Order.query.filter_by(customer_id=user_id)

    # Admins can pass ?customer_id= to view any customer's orders
    if claims.get("role") == "admin":
        cid = request.args.get("customer_id")
        if cid:
            query = Order.query.filter_by(customer_id=cid)

    paginated = query.order_by(Order.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    return jsonify({
        "orders": [_order_summary(o) for o in paginated.items],
        "total": paginated.total,
        "pages": paginated.pages,
        "page": page,
    }), 200


@orders_bp.get("/<string:order_id>")
@jwt_required_cookie
@api_limit
def get_order(order_id: str):
    user_id = get_jwt_identity()
    claims = get_jwt()
    order = Order.query.get_or_404(order_id)

    # Only the customer, the restaurant owner, drivers, or admins can see it
    is_customer = str(order.customer_id) == user_id
    is_admin = claims.get("role") in ("admin", "driver")
    is_owner = (
        claims.get("role") == "restaurant_owner"
        and str(order.restaurant.owner_id) == user_id
    )
    if not (is_customer or is_admin or is_owner):
        return jsonify({"error": "Forbidden."}), 403

    return jsonify(_order_detail(order)), 200


@orders_bp.patch("/<string:order_id>/status")
@jwt_required_cookie
@api_limit
def update_order_status(order_id: str):
    schema = OrderStatusUpdateSchema()
    try:
        data = schema.load(request.get_json(silent=True) or {})
    except ValidationError as err:
        return jsonify({"errors": err.messages}), 422

    actor_id = get_jwt_identity()
    actor_role = get_jwt().get("role", "customer")

    try:
        order = transition_order_status(
            order_id=order_id,
            new_status=data["status"],
            actor_id=actor_id,
            actor_role=actor_role,
        )
    except OrderError as exc:
        return jsonify({"error": str(exc)}), exc.status_code

    return jsonify(_order_summary(order)), 200


@orders_bp.post("/<string:order_id>/review")
@jwt_required_cookie
@api_limit
def leave_review(order_id: str):
    schema = ReviewCreateSchema()
    try:
        data = schema.load(request.get_json(silent=True) or {})
    except ValidationError as err:
        return jsonify({"errors": err.messages}), 422

    user_id = get_jwt_identity()
    order = Order.query.get_or_404(order_id)

    if str(order.customer_id) != user_id:
        return jsonify({"error": "You can only review your own orders."}), 403

    if order.status != OrderStatus.DELIVERED:
        return jsonify({"error": "You can only review delivered orders."}), 400

    if order.review:
        return jsonify({"error": "You have already reviewed this order."}), 409

    review = Review(
        order_id=order.id,
        customer_id=user_id,
        restaurant_id=order.restaurant_id,
        rating=data["rating"],
        comment=data.get("comment", ""),
    )
    db.session.add(review)

    # Update restaurant denormalized rating
    restaurant = order.restaurant
    total_rating = (restaurant.rating or 0) * restaurant.review_count + data["rating"]
    restaurant.review_count += 1
    from decimal import Decimal
    restaurant.rating = Decimal(str(total_rating / restaurant.review_count)).quantize(
        Decimal("0.01")
    )

    db.session.commit()
    return jsonify({
        "id": str(review.id),
        "rating": review.rating,
        "comment": review.comment,
        "created_at": review.created_at.isoformat(),
    }), 201


# ---------------------------------------------------------------------------
# Serializers
# ---------------------------------------------------------------------------

def _order_summary(o: Order) -> dict:
    return {
        "id": str(o.id),
        "status": o.status.value,
        "restaurant_name": o.restaurant.name if o.restaurant else None,
        "restaurant_slug": o.restaurant.slug if o.restaurant else None,
        "total": str(o.total),
        "item_count": sum(i.quantity for i in o.items),
        "created_at": o.created_at.isoformat() if o.created_at else None,
    }


def _order_detail(o: Order) -> dict:
    return {
        "id": str(o.id),
        "status": o.status.value,
        "restaurant": {
            "id": str(o.restaurant_id),
            "name": o.restaurant.name if o.restaurant else None,
            "slug": o.restaurant.slug if o.restaurant else None,
        },
        "items": [
            {
                "id": str(i.id),
                "name": i.name_snapshot,
                "price": str(i.price_snapshot),
                "quantity": i.quantity,
                "subtotal": str(i.price_snapshot * i.quantity),
                "special_instructions": i.special_instructions,
            }
            for i in o.items
        ],
        "subtotal": str(o.subtotal),
        "delivery_fee": str(o.delivery_fee),
        "tax": str(o.tax),
        "total": str(o.total),
        "delivery_address": o.delivery_address_snapshot,
        "special_instructions": o.special_instructions,
        "stripe_payment_intent_id": o.stripe_payment_intent_id,
        "created_at": o.created_at.isoformat() if o.created_at else None,
        "updated_at": o.updated_at.isoformat() if o.updated_at else None,
    }
