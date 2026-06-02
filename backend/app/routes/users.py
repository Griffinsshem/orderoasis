"""
routes/users.py — User Profile Endpoints
-----------------------------------------
Handles reading and updating user profiles.
Admin endpoints for user management.
"""

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from marshmallow import ValidationError
from app.extensions import db
from app.models.user import User, UserRole
from app.schemas.user_schema import UserUpdateSchema, AdminUserUpdateSchema
from app.middleware.auth_middleware import require_role, get_current_user
from app.utils.logger import get_logger

logger = get_logger(__name__)

users_bp = Blueprint("users", __name__)

user_update_schema       = UserUpdateSchema()
admin_user_update_schema = AdminUserUpdateSchema()



@users_bp.route("/me", methods=["GET"])
@jwt_required()
def get_profile():
    """GET /api/users/me — return current user profile."""
    user = get_current_user()
    if not user:
        return jsonify({"error": "not_found", "message": "User not found."}), 404
    return jsonify({"user": user.to_dict()}), 200



@users_bp.route("/me", methods=["PATCH"])
@jwt_required()
def update_profile():
    """
    PATCH /api/users/me — update full_name or phone_number.
    Email and role cannot be changed by the user themselves.
    """
    try:
        data = user_update_schema.load(request.get_json() or {})
    except ValidationError as e:
        return jsonify({"error": "validation_error", "messages": e.messages}), 400

    user = get_current_user()
    if not user:
        return jsonify({"error": "not_found", "message": "User not found."}), 404

    if "full_name" in data:
        user.full_name = data["full_name"]
    if "phone_number" in data:
        user.phone_number = data["phone_number"]

    db.session.commit()
    return jsonify({"message": "Profile updated.", "user": user.to_dict()}), 200



@users_bp.route("/", methods=["GET"])
@jwt_required()
@require_role(UserRole.ADMIN)
def list_users():
    """
    GET /api/users/ — list all users (admin only).
    Supports pagination: ?page=1&per_page=20
    Supports filtering: ?role=customer&is_active=true
    """
    page     = request.args.get("page", 1, type=int)
    per_page = min(request.args.get("per_page", 20, type=int), 100)
    role     = request.args.get("role")
    is_active = request.args.get("is_active")

    query = User.query

    if role:
        query = query.filter_by(role=role)
    if is_active is not None:
        query = query.filter_by(is_active=is_active.lower() == "true")

    pagination = query.order_by(User.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    return jsonify({
        "users": [u.to_dict() for u in pagination.items],
        "total": pagination.total,
        "pages": pagination.pages,
        "current_page": page,
    }), 200



@users_bp.route("/<int:user_id>", methods=["GET"])
@jwt_required()
@require_role(UserRole.ADMIN)
def get_user(user_id: int):
    """GET /api/users/<id> — get any user by ID (admin only)."""
    user = User.query.get(user_id)
    if not user:
        return jsonify({"error": "not_found", "message": "User not found."}), 404
    return jsonify({"user": user.to_dict()}), 200



@users_bp.route("/<int:user_id>", methods=["PATCH"])
@jwt_required()
@require_role(UserRole.ADMIN)
def admin_update_user(user_id: int):
    """
    PATCH /api/users/<id> — admin can update role and is_active.
    Used to ban users or promote to restaurant_owner/admin.
    """
    try:
        data = admin_user_update_schema.load(request.get_json() or {})
    except ValidationError as e:
        return jsonify({"error": "validation_error", "messages": e.messages}), 400

    user = User.query.get(user_id)
    if not user:
        return jsonify({"error": "not_found", "message": "User not found."}), 404

    current_id = int(get_jwt_identity())
    if user_id == current_id and data.get("is_active") is False:
        return jsonify({"error": "forbidden", "message": "You cannot deactivate your own account."}), 403

    if "role" in data:
        user.role = data["role"]
    if "is_active" in data:
        user.is_active = data["is_active"]

    db.session.commit()
    logger.info(f"Admin {current_id} updated user {user_id}: {data}")

    return jsonify({"message": "User updated.", "user": user.to_dict()}), 200
