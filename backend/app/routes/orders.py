"""
Orders blueprint — place order, list orders, update status, leave review.
"""
import logging
import uuid
from datetime import datetime, timedelta, timezone
from flask import Blueprint, request, jsonify, abort
from flask_jwt_extended import get_jwt_identity, get_jwt
from marshmallow import ValidationError
from sqlalchemy.orm import joinedload, selectinload

from app.extensions import db
from app.models.order import Order, OrderStatus, VALID_TRANSITIONS
from app.models.restaurant import Restaurant
from app.models.user import User
from app.services.demo import is_demo_user
from app.models.review import Review
from app.schemas import PlaceOrderSchema, OrderStatusUpdateSchema, ReviewCreateSchema
from app.services import OrderError, place_order, transition_order_status
from app.middleware import jwt_required_cookie, roles_required, api_limit

orders_bp = Blueprint("orders", __name__, url_prefix="/api/v1/orders")
logger = logging.getLogger(__name__)

DEMO_DAILY_ORDER_CAP = 50


def _valid_uuid_or_404(value: str) -> str:
    """A malformed id can never match an order, so answer 404 instead of letting the database error."""
    try:
        uuid.UUID(str(value))
    except ValueError:
        abort(404)
    return value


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

    # The shared demo account is public, so cap how many orders it can pile up per day
    if is_demo_user(User.query.get(customer_id)):
        since = datetime.now(timezone.utc) - timedelta(days=1)
        recent = Order.query.filter(Order.customer_id == customer_id, Order.created_at >= since).count()
        if recent >= DEMO_DAILY_ORDER_CAP:
            return jsonify({"error": "The demo account has reached today's order limit. "
                                     "Create your own account to keep ordering."}), 429

    idempotency_key = (request.headers.get("Idempotency-Key") or "").strip() or None
    if idempotency_key and not (8 <= len(idempotency_key) <= 64 and idempotency_key.isascii()
                                and idempotency_key.replace("-", "").replace("_", "").isalnum()):
        return jsonify({"error": "Idempotency-Key must be 8-64 letters, digits, '-' or '_'."}), 400

    try:
        order, created = place_order(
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
            idempotency_key=idempotency_key,
        )
    except OrderError as exc:
        return jsonify({"error": str(exc)}), exc.status_code

    return jsonify(_order_detail(order)), 201 if created else 200


@orders_bp.get("/")
@jwt_required_cookie
@api_limit
def list_orders():
    """List the authenticated customer's orders (most recent first)."""
    user_id = get_jwt_identity()
    claims = get_jwt()
    page = request.args.get("page", 1, type=int)
    per_page = min(request.args.get("per_page", 20, type=int), 50)

    # Load items and restaurants in bulk so a page of orders costs a handful of queries
    loaders = (selectinload(Order.items), joinedload(Order.restaurant))
    query = Order.query.options(*loaders).filter_by(customer_id=user_id)

    # Admins can pass ?customer_id= to view any customer's orders
    if claims.get("role") == "admin":
        cid = request.args.get("customer_id")
        if cid:
            query = Order.query.options(*loaders).filter_by(customer_id=cid)

    paginated = query.order_by(Order.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    return jsonify({
        "items": [_order_summary(o) for o in paginated.items],
        "total": paginated.total,
        "pages": paginated.pages,
        "page": page,
        "per_page": per_page,
    }), 200


@orders_bp.get("/<string:order_id>")
@jwt_required_cookie
@api_limit
def get_order(order_id: str):
    user_id = get_jwt_identity()
    claims = get_jwt()
    _valid_uuid_or_404(order_id)
    order = (
        Order.query.options(selectinload(Order.items), joinedload(Order.restaurant))
        .filter_by(id=order_id).first_or_404()
    )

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
    _valid_uuid_or_404(order_id)
    order = Order.query.get_or_404(order_id)

    if str(order.customer_id) != user_id:
        return jsonify({"error": "You can only review your own orders."}), 403

    if order.status != OrderStatus.DELIVERED:
        return jsonify({"error": "You can only review delivered orders."}), 400

    if order.review:
        return jsonify({"error": "You have already reviewed this order."}), 409

    review = Review(
        order_id=order.id,
        user_id=user_id,
        restaurant_id=order.restaurant_id,
        rating=data["rating"],
        comment=data.get("comment", ""),
    )
    db.session.add(review)

    # Update restaurant denormalized rating (lock the row so two reviews cannot overwrite each other)
    restaurant = Restaurant.query.filter_by(id=order.restaurant_id).with_for_update().first()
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

def _num(v):
    return float(v) if v is not None else 0.0


def _order_detail(o: Order) -> dict:
    """Order shape consumed by the frontend (numeric amounts, flat names)."""
    return {
        "id": str(o.id),
        "status": o.status.value,
        "restaurant_id": str(o.restaurant_id),
        "restaurant_name": o.restaurant.name if o.restaurant else None,
        "restaurant_slug": o.restaurant.slug if o.restaurant else None,
        "customer_id": str(o.customer_id),
        "items": [
            {
                "id": str(i.id),
                "menu_item_id": str(i.menu_item_id),
                "name_snapshot": i.name_snapshot,
                "price_snapshot": _num(i.price_snapshot),
                "unit_price": _num(i.price_snapshot),
                "quantity": i.quantity,
                "subtotal": _num(i.line_total),
                "special_instructions": i.special_instructions,
            }
            for i in o.items
        ],
        "subtotal": _num(o.subtotal),
        "delivery_fee": _num(o.delivery_fee),
        "tax_amount": _num(o.tax),
        "total_amount": _num(o.total),
        "delivery_address": o.delivery_address_snapshot,
        "special_instructions": o.special_instructions,
        "is_paid": o.is_paid,
        "created_at": o.created_at.isoformat() if o.created_at else None,
        "updated_at": o.updated_at.isoformat() if o.updated_at else None,
    }


# Lists use the same shape (the UI needs item counts and totals).
_order_summary = _order_detail
