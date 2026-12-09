"""
Restaurant blueprint — public listing + owner CRUD.
"""
import logging
from flask import Blueprint, request, jsonify
from flask_jwt_extended import get_jwt_identity, get_jwt
from marshmallow import ValidationError
import slugify

from app.extensions import db
from app.models.restaurant import Restaurant
from app.models.menu import MenuItem
from app.schemas import (
    RestaurantCreateSchema,
    RestaurantUpdateSchema,
    MenuItemCreateSchema,
    MenuItemUpdateSchema,
)
from app.middleware import jwt_required_cookie, roles_required, api_limit

restaurants_bp = Blueprint("restaurants", __name__, url_prefix="/api/v1/restaurants")
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Public endpoints
# ---------------------------------------------------------------------------

@restaurants_bp.get("/")
@api_limit
def list_restaurants():
    """Paginated list of active restaurants. Supports ?city=&cuisine=&search=."""
    page = request.args.get("page", 1, type=int)
    per_page = min(request.args.get("per_page", 20, type=int), 50)
    city = request.args.get("city")
    cuisine = request.args.get("cuisine")
    search = request.args.get("search")

    query = Restaurant.query.filter_by(deleted_at=None)

    if city:
        query = query.filter(Restaurant.city.ilike(f"%{city}%"))
    if cuisine:
        query = query.filter(Restaurant.cuisine_type.ilike(f"%{cuisine}%"))
    if search:
        query = query.filter(
            Restaurant.name.ilike(f"%{search}%") |
            Restaurant.description.ilike(f"%{search}%")
        )

    paginated = query.order_by(Restaurant.rating.desc(), Restaurant.name).paginate(
        page=page, per_page=per_page, error_out=False
    )

    summaries = [_restaurant_summary(r) for r in paginated.items]
    return jsonify({
        "items": summaries,
        "restaurants": summaries,  # legacy key
        "total": paginated.total,
        "pages": paginated.pages,
        "page": page,
        "per_page": per_page,
    }), 200


@restaurants_bp.get("/<string:slug>")
@api_limit
def get_restaurant(slug: str):
    restaurant = Restaurant.query.filter_by(slug=slug, deleted_at=None).first_or_404()
    menu_items = MenuItem.query.filter_by(
        restaurant_id=restaurant.id, deleted_at=None, is_available=True
    ).order_by(MenuItem.category, MenuItem.name).all()

    data = _restaurant_detail(restaurant)
    data["menu_items"] = [_menu_item_dict(m) for m in menu_items]
    data["menu"] = data["menu_items"]  # legacy key
    return jsonify(data), 200


# ---------------------------------------------------------------------------
# Owner endpoints (restaurant_owner role required)
# ---------------------------------------------------------------------------

def _own_restaurant_or_none(restaurant_id: str):
    """Return the restaurant if the caller owns it (or is admin), else None."""
    try:
        restaurant = Restaurant.query.filter_by(id=restaurant_id, deleted_at=None).first()
    except Exception:
        return None
    if restaurant is None:
        return None
    if get_jwt().get("role") == "admin" or str(restaurant.owner_id) == get_jwt_identity():
        return restaurant
    return None


@restaurants_bp.get("/mine")
@roles_required("restaurant_owner", "admin")
def my_restaurant():
    """The first restaurant owned by the caller (dashboard entry point)."""
    restaurant = (
        Restaurant.query.filter_by(owner_id=get_jwt_identity(), deleted_at=None)
        .order_by(Restaurant.created_at)
        .first()
    )
    if restaurant is None:
        return jsonify({"error": "You have no restaurant yet."}), 404
    return jsonify(_restaurant_detail(restaurant)), 200


@restaurants_bp.get("/<string:restaurant_id>/stats")
@roles_required("restaurant_owner", "admin")
def restaurant_stats(restaurant_id: str):
    from datetime import datetime, timezone
    from sqlalchemy import func
    from app.models.order import Order, OrderStatus

    restaurant = _own_restaurant_or_none(restaurant_id)
    if restaurant is None:
        return jsonify({"error": "Restaurant not found."}), 404

    now = datetime.now(timezone.utc)
    start_of_day = now.replace(hour=0, minute=0, second=0, microsecond=0)
    start_of_month = start_of_day.replace(day=1)
    counted = [OrderStatus.CANCELLED, OrderStatus.REFUNDED]

    base = Order.query.filter(Order.restaurant_id == restaurant.id)

    def revenue_since(since):
        total = (
            db.session.query(func.coalesce(func.sum(Order.total), 0))
            .filter(Order.restaurant_id == restaurant.id,
                    Order.created_at >= since,
                    ~Order.status.in_(counted))
            .scalar()
        )
        return float(total or 0)

    return jsonify({
        "total_orders": base.count(),
        "pending_orders": base.filter(Order.status == OrderStatus.PENDING).count(),
        "revenue_today": revenue_since(start_of_day),
        "revenue_month": revenue_since(start_of_month),
        "avg_rating": float(restaurant.rating or 0),
    }), 200


@restaurants_bp.get("/<string:restaurant_id>/orders")
@roles_required("restaurant_owner", "admin")
def restaurant_orders(restaurant_id: str):
    from app.models.order import Order, OrderStatus
    from app.routes.orders import _order_detail

    restaurant = _own_restaurant_or_none(restaurant_id)
    if restaurant is None:
        return jsonify({"error": "Restaurant not found."}), 404

    query = Order.query.filter(Order.restaurant_id == restaurant.id)
    if request.args.get("status") == "active":
        query = query.filter(Order.status.in_([
            OrderStatus.PENDING, OrderStatus.CONFIRMED,
            OrderStatus.PREPARING, OrderStatus.OUT_FOR_DELIVERY,
        ]))
    orders = query.order_by(Order.created_at.desc()).limit(100).all()
    return jsonify([_order_detail(o) for o in orders]), 200


@restaurants_bp.get("/<string:restaurant_id>/menu")
@roles_required("restaurant_owner", "admin")
def restaurant_menu(restaurant_id: str):
    restaurant = _own_restaurant_or_none(restaurant_id)
    if restaurant is None:
        return jsonify({"error": "Restaurant not found."}), 404
    items = (
        MenuItem.query.filter_by(restaurant_id=restaurant.id, deleted_at=None)
        .order_by(MenuItem.category, MenuItem.name).all()
    )
    return jsonify([_menu_item_dict(m) for m in items]), 200


@restaurants_bp.post("/")
@roles_required("restaurant_owner", "admin")
def create_restaurant():
    schema = RestaurantCreateSchema()
    try:
        data = schema.load(request.get_json(silent=True) or {})
    except ValidationError as err:
        return jsonify({"errors": err.messages}), 422

    owner_id = get_jwt_identity()
    slug_base = slugify.slugify(data["name"])
    slug = slug_base
    counter = 1
    while Restaurant.query.filter_by(slug=slug).first():
        slug = f"{slug_base}-{counter}"
        counter += 1

    restaurant = Restaurant(owner_id=owner_id, slug=slug, **{
        k: data[k] for k in data
        if k not in ("opening_hours",)
    })
    if data.get("opening_hours"):
        restaurant.opening_hours = data["opening_hours"]

    db.session.add(restaurant)
    db.session.commit()
    return jsonify(_restaurant_detail(restaurant)), 201


@restaurants_bp.patch("/<string:restaurant_id>")
@roles_required("restaurant_owner", "admin")
def update_restaurant(restaurant_id: str):
    restaurant = Restaurant.query.filter_by(id=restaurant_id, deleted_at=None).first_or_404()

    # Ownership check
    claims = get_jwt()
    if claims.get("role") != "admin" and str(restaurant.owner_id) != get_jwt_identity():
        return jsonify({"error": "Forbidden."}), 403

    schema = RestaurantUpdateSchema()
    try:
        data = schema.load(request.get_json(silent=True) or {}, partial=True)
    except ValidationError as err:
        return jsonify({"errors": err.messages}), 422

    for field, value in data.items():
        if value is not None:
            setattr(restaurant, field, value)

    db.session.commit()
    return jsonify(_restaurant_detail(restaurant)), 200


@restaurants_bp.delete("/<string:restaurant_id>")
@roles_required("restaurant_owner", "admin")
def delete_restaurant(restaurant_id: str):
    restaurant = Restaurant.query.filter_by(id=restaurant_id, deleted_at=None).first_or_404()
    claims = get_jwt()
    if claims.get("role") != "admin" and str(restaurant.owner_id) != get_jwt_identity():
        return jsonify({"error": "Forbidden."}), 403

    from datetime import datetime, timezone
    restaurant.deleted_at = datetime.now(timezone.utc)
    db.session.commit()
    return jsonify({"message": "Restaurant deleted."}), 200


# ---------------------------------------------------------------------------
# Menu management (owner only)
# ---------------------------------------------------------------------------

@restaurants_bp.post("/<string:restaurant_id>/menu")
@roles_required("restaurant_owner", "admin")
def add_menu_item(restaurant_id: str):
    restaurant = Restaurant.query.filter_by(id=restaurant_id, deleted_at=None).first_or_404()
    claims = get_jwt()
    if claims.get("role") != "admin" and str(restaurant.owner_id) != get_jwt_identity():
        return jsonify({"error": "Forbidden."}), 403

    schema = MenuItemCreateSchema()
    try:
        data = schema.load(request.get_json(silent=True) or {})
    except ValidationError as err:
        return jsonify({"errors": err.messages}), 422

    item = MenuItem(restaurant_id=restaurant.id, **data)
    db.session.add(item)
    db.session.commit()
    return jsonify(_menu_item_dict(item)), 201


@restaurants_bp.patch("/<string:restaurant_id>/menu/<string:item_id>")
@roles_required("restaurant_owner", "admin")
def update_menu_item(restaurant_id: str, item_id: str):
    item = MenuItem.query.filter_by(
        id=item_id, restaurant_id=restaurant_id, deleted_at=None
    ).first_or_404()
    restaurant = item.restaurant
    claims = get_jwt()
    if claims.get("role") != "admin" and str(restaurant.owner_id) != get_jwt_identity():
        return jsonify({"error": "Forbidden."}), 403

    schema = MenuItemUpdateSchema()
    try:
        data = schema.load(request.get_json(silent=True) or {}, partial=True)
    except ValidationError as err:
        return jsonify({"errors": err.messages}), 422

    for field, value in data.items():
        if value is not None:
            setattr(item, field, value)
    db.session.commit()
    return jsonify(_menu_item_dict(item)), 200


@restaurants_bp.delete("/<string:restaurant_id>/menu/<string:item_id>")
@roles_required("restaurant_owner", "admin")
def delete_menu_item(restaurant_id: str, item_id: str):
    item = MenuItem.query.filter_by(
        id=item_id, restaurant_id=restaurant_id, deleted_at=None
    ).first_or_404()
    restaurant = item.restaurant
    claims = get_jwt()
    if claims.get("role") != "admin" and str(restaurant.owner_id) != get_jwt_identity():
        return jsonify({"error": "Forbidden."}), 403

    from datetime import datetime, timezone
    item.deleted_at = datetime.now(timezone.utc)
    db.session.commit()
    return jsonify({"message": "Menu item deleted."}), 200


# ---------------------------------------------------------------------------
# Serializers
# ---------------------------------------------------------------------------

def _restaurant_summary(r: Restaurant) -> dict:
    """Public list shape. Field names match what the frontend consumes."""
    return {
        "id": str(r.id),
        "name": r.name,
        "slug": r.slug,
        "description": r.description,
        "city": r.city,
        "address": r.address,
        "cuisine_type": r.cuisine_type,
        "logo_url": r.image_url,
        "cover_url": r.banner_url,
        "rating": float(r.rating) if r.rating is not None else 0.0,
        "review_count": r.review_count,
        "is_open": r.is_open,
        "is_active": r.is_active,
        "delivery_fee": float(r.delivery_fee) if r.delivery_fee is not None else 0.0,
        "min_order": float(r.min_order_amount) if r.min_order_amount is not None else 0.0,
        "avg_delivery_minutes": r.estimated_delivery_minutes,
    }


def _restaurant_detail(r: Restaurant) -> dict:
    d = _restaurant_summary(r)
    d.update({
        "latitude": float(r.latitude) if r.latitude is not None else None,
        "longitude": float(r.longitude) if r.longitude is not None else None,
        "delivery_radius_km": float(r.delivery_radius_km) if r.delivery_radius_km is not None else None,
        "opening_hours": r.opening_hours,
        "owner_id": str(r.owner_id),
        "created_at": r.created_at.isoformat() if r.created_at else None,
    })
    return d


def _menu_item_dict(m: MenuItem) -> dict:
    return {
        "id": str(m.id),
        "restaurant_id": str(m.restaurant_id),
        "name": m.name,
        "description": m.description,
        "price": float(m.price),
        "category": m.category,
        "image_url": m.image_url,
        "is_vegetarian": m.is_vegetarian,
        "is_vegan": m.is_vegan,
        "is_gluten_free": m.is_gluten_free,
        "is_featured": m.is_featured,
        "is_available": m.is_available,
        "is_spicy": (m.spice_level or 0) > 0,
        "spice_level": m.spice_level,
        "preparation_time": m.preparation_time_minutes,
    }
