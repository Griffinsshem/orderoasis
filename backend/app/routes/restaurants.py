"""
routes/restaurants.py — Restaurant Management Endpoints
--------------------------------------------------------
Public: browse/search restaurants
Protected: create, update, approve restaurants
"""

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from marshmallow import ValidationError
from app.extensions import db
from app.models.user import UserRole
from app.models.restaurant import Restaurant
from app.schemas.restaurant_schema import RestaurantCreateSchema, RestaurantUpdateSchema
from app.middleware.auth_middleware import require_role, require_verified_email, get_current_user
from app.utils.logger import get_logger

logger = get_logger(__name__)

restaurants_bp = Blueprint("restaurants", __name__)

create_schema = RestaurantCreateSchema()
update_schema = RestaurantUpdateSchema()



@restaurants_bp.route("/", methods=["GET"])
def list_restaurants():
    """
    GET /api/restaurants/
    Public endpoint — no auth required.
    Supports: ?city=Nairobi&cuisine=pizza&page=1&per_page=12
    Only returns approved + active restaurants.
    """
    page      = request.args.get("page", 1, type=int)
    per_page  = min(request.args.get("per_page", 12, type=int), 50)
    city      = request.args.get("city")
    cuisine   = request.args.get("cuisine")
    search    = request.args.get("search")

    query = Restaurant.query.filter_by(is_active=True, is_approved=True)

    if city:
        query = query.filter(Restaurant.city.ilike(f"%{city}%"))
    if cuisine:
        query = query.filter(Restaurant.cuisine_type.ilike(f"%{cuisine}%"))
    if search:
        query = query.filter(Restaurant.name.ilike(f"%{search}%"))

    pagination = query.order_by(Restaurant.average_rating.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    return jsonify({
        "restaurants": [r.to_dict() for r in pagination.items],
        "total": pagination.total,
        "pages": pagination.pages,
        "current_page": page,
    }), 200



@restaurants_bp.route("/<int:restaurant_id>", methods=["GET"])
def get_restaurant(restaurant_id: int):
    """GET /api/restaurants/<id> — public, returns approved restaurant."""
    restaurant = Restaurant.query.filter_by(
        id=restaurant_id, is_active=True, is_approved=True
    ).first()

    if not restaurant:
        return jsonify({"error": "not_found", "message": "Restaurant not found."}), 404

    return jsonify({"restaurant": restaurant.to_dict()}), 200



@restaurants_bp.route("/", methods=["POST"])
@jwt_required()
@require_verified_email()
@require_role(UserRole.RESTAURANT_OWNER, UserRole.ADMIN)
def create_restaurant():
    """
    POST /api/restaurants/
    Restaurant owners can create ONE restaurant.
    Admins can create on behalf of any owner.
    New restaurants require admin approval before going live.
    """
    try:
        data = create_schema.load(request.get_json() or {})
    except ValidationError as e:
        return jsonify({"error": "validation_error", "messages": e.messages}), 400

    user = get_current_user()

    # Non-admins can only have one restaurant
    if not user.is_admin:
        existing = Restaurant.query.filter_by(owner_id=user.id).first()
        if existing:
            return jsonify({
                "error": "conflict",
                "message": "You already have a restaurant. Contact support to add more."
            }), 409

    restaurant = Restaurant()
    restaurant.owner_id = user.id
    restaurant.name = data["name"]
    restaurant.description = data.get("description")
    restaurant.phone_number = data.get("phone_number")
    restaurant.email = data.get("email")
    restaurant.address_line1 = data["address_line1"]
    restaurant.address_line2 = data.get("address_line2")
    restaurant.city = data["city"]
    restaurant.country = data.get("country", "Kenya")
    restaurant.cuisine_type = data.get("cuisine_type")
    restaurant.minimum_order_cents = data.get("minimum_order_cents", 0)
    restaurant.delivery_fee_cents = data.get("delivery_fee_cents", 0)
    restaurant.estimated_delivery_minutes = data.get("estimated_delivery_minutes", 30)

    # Admins get auto-approved; owners wait for review
    restaurant.is_approved = user.is_admin

    db.session.add(restaurant)
    db.session.commit()

    logger.info(f"Restaurant created: id={restaurant.id} owner={user.id}")

    return jsonify({
        "message": "Restaurant created. Pending admin approval." if not user.is_admin else "Restaurant created and approved.",
        "restaurant": restaurant.to_dict()
    }), 201



@restaurants_bp.route("/<int:restaurant_id>", methods=["PATCH"])
@jwt_required()
@require_role(UserRole.RESTAURANT_OWNER, UserRole.ADMIN)
def update_restaurant(restaurant_id: int):
    """
    PATCH /api/restaurants/<id>
    Owner can only update THEIR restaurant.
    Admin can update any restaurant.
    """
    try:
        data = update_schema.load(request.get_json() or {})
    except ValidationError as e:
        return jsonify({"error": "validation_error", "messages": e.messages}), 400

    restaurant = Restaurant.query.get(restaurant_id)
    if not restaurant:
        return jsonify({"error": "not_found", "message": "Restaurant not found."}), 404

    user = get_current_user()

    if not user.is_admin and restaurant.owner_id != user.id:
        return jsonify({"error": "forbidden", "message": "You do not own this restaurant."}), 403

    # Apply only the fields that were sent
    for field in ["name", "description", "phone_number", "email",
                  "address_line1", "address_line2", "city", "cuisine_type",
                  "minimum_order_cents", "delivery_fee_cents",
                  "estimated_delivery_minutes", "is_open"]:
        if field in data:
            setattr(restaurant, field, data[field])

    db.session.commit()
    return jsonify({"message": "Restaurant updated.", "restaurant": restaurant.to_dict()}), 200



@restaurants_bp.route("/<int:restaurant_id>/approve", methods=["POST"])
@jwt_required()
@require_role(UserRole.ADMIN)
def approve_restaurant(restaurant_id: int):
    """POST /api/restaurants/<id>/approve — admin approves a restaurant."""
    restaurant = Restaurant.query.get(restaurant_id)
    if not restaurant:
        return jsonify({"error": "not_found", "message": "Restaurant not found."}), 404

    restaurant.is_approved = True
    db.session.commit()

    logger.info(f"Restaurant approved: id={restaurant_id} by admin={get_jwt_identity()}")
    return jsonify({"message": "Restaurant approved and now visible to customers."}), 200



@restaurants_bp.route("/my", methods=["GET"])
@jwt_required()
@require_role(UserRole.RESTAURANT_OWNER, UserRole.ADMIN)
def get_my_restaurant():
    """GET /api/restaurants/my — owner gets their own restaurant."""
    user = get_current_user()
    restaurant = Restaurant.query.filter_by(owner_id=user.id).first()

    if not restaurant:
        return jsonify({"error": "not_found", "message": "You do not have a restaurant yet."}), 404

    return jsonify({"restaurant": restaurant.to_dict()}), 200
