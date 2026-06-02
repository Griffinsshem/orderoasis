"""
routes/menu.py — Menu Item Endpoints
--------------------------------------
Public: view menu items for a restaurant
Protected: add, update, delete menu items (restaurant owner only)
"""

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from marshmallow import ValidationError
from app.extensions import db
from app.models.user import UserRole
from app.models.restaurant import Restaurant
from app.models.menu import MenuItem
from app.schemas.menu_schema import MenuItemCreateSchema, MenuItemUpdateSchema
from app.middleware.auth_middleware import require_role, get_current_user
from app.utils.logger import get_logger

logger = get_logger(__name__)

menu_bp = Blueprint("menu", __name__)

create_schema = MenuItemCreateSchema()
update_schema = MenuItemUpdateSchema()



@menu_bp.route("/restaurant/<int:restaurant_id>", methods=["GET"])
def get_menu(restaurant_id: int):
    """
    GET /api/menu/restaurant/<id>
    Public — returns all available menu items for a restaurant.
    Supports: ?category=main_course
    """
    restaurant = Restaurant.query.filter_by(
        id=restaurant_id, is_active=True, is_approved=True
    ).first()

    if not restaurant:
        return jsonify({"error": "not_found", "message": "Restaurant not found."}), 404

    category = request.args.get("category")
    query = MenuItem.query.filter_by(
        restaurant_id=restaurant_id, is_available=True
    )

    if category:
        query = query.filter_by(category=category)

    items = query.order_by(MenuItem.category, MenuItem.name).all()

    return jsonify({
        "restaurant_id": restaurant_id,
        "restaurant_name": restaurant.name,
        "items": [item.to_dict() for item in items],
        "total": len(items)
    }), 200



@menu_bp.route("/<int:item_id>", methods=["GET"])
def get_menu_item(item_id: int):
    """GET /api/menu/<id> — public, single menu item."""
    item = MenuItem.query.filter_by(id=item_id, is_available=True).first()
    if not item:
        return jsonify({"error": "not_found", "message": "Menu item not found."}), 404
    return jsonify({"item": item.to_dict()}), 200



@menu_bp.route("/", methods=["POST"])
@jwt_required()
@require_role(UserRole.RESTAURANT_OWNER, UserRole.ADMIN)
def add_menu_item():
    """
    POST /api/menu/
    Add a new item to the owner's restaurant menu.
    Body must include restaurant_id.
    """
    try:
        data = create_schema.load(request.get_json() or {})
    except ValidationError as e:
        return jsonify({"error": "validation_error", "messages": e.messages}), 400

    user = get_current_user()

    restaurant_id = (request.get_json() or {}).get("restaurant_id")
    if not restaurant_id:
        return jsonify({"error": "validation_error", "messages": {"restaurant_id": ["Required."]}}), 400

    restaurant = Restaurant.query.get(restaurant_id)
    if not restaurant:
        return jsonify({"error": "not_found", "message": "Restaurant not found."}), 404

    if not user.is_admin and restaurant.owner_id != user.id:
        return jsonify({"error": "forbidden", "message": "You do not own this restaurant."}), 403

    item = MenuItem()
    item.restaurant_id = restaurant_id
    item.name = data["name"]
    item.description = data.get("description")
    item.category = data.get("category", "main_course")
    item.price_cents = data["price_cents"]
    item.image_url = data.get("image_url")
    item.is_available = data.get("is_available", True)
    item.is_vegetarian = data.get("is_vegetarian", False)
    item.is_vegan = data.get("is_vegan", False)
    item.is_gluten_free = data.get("is_gluten_free", False)
    item.preparation_time_minutes = data.get("preparation_time_minutes", 15)

    db.session.add(item)
    db.session.commit()

    return jsonify({"message": "Menu item added.", "item": item.to_dict()}), 201



@menu_bp.route("/<int:item_id>", methods=["PATCH"])
@jwt_required()
@require_role(UserRole.RESTAURANT_OWNER, UserRole.ADMIN)
def update_menu_item(item_id: int):
    """PATCH /api/menu/<id> — update a menu item (owner only)."""
    try:
        data = update_schema.load(request.get_json() or {})
    except ValidationError as e:
        return jsonify({"error": "validation_error", "messages": e.messages}), 400

    item = MenuItem.query.get(item_id)
    if not item:
        return jsonify({"error": "not_found", "message": "Menu item not found."}), 404

    user = get_current_user()
    restaurant = Restaurant.query.get(item.restaurant_id)

    if not user.is_admin and restaurant.owner_id != user.id:
        return jsonify({"error": "forbidden", "message": "You do not own this menu item."}), 403

    for field in ["name", "description", "category", "price_cents",
                  "image_url", "is_available", "is_vegetarian",
                  "is_vegan", "is_gluten_free", "preparation_time_minutes"]:
        if field in data:
            setattr(item, field, data[field])

    db.session.commit()
    return jsonify({"message": "Menu item updated.", "item": item.to_dict()}), 200



@menu_bp.route("/<int:item_id>", methods=["DELETE"])
@jwt_required()
@require_role(UserRole.RESTAURANT_OWNER, UserRole.ADMIN)
def delete_menu_item(item_id: int):
    """
    DELETE /api/menu/<id>
    Soft delete — sets is_available=False instead of removing from DB.
    Preserves historical order records that reference this item.
    """
    item = MenuItem.query.get(item_id)
    if not item:
        return jsonify({"error": "not_found", "message": "Menu item not found."}), 404

    user = get_current_user()
    restaurant = Restaurant.query.get(item.restaurant_id)

    if not user.is_admin and restaurant.owner_id != user.id:
        return jsonify({"error": "forbidden", "message": "You do not own this menu item."}), 403

    item.is_available = False
    db.session.commit()

    return jsonify({"message": "Menu item removed from menu."}), 200
