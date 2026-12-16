"""
Users blueprint — profile management, admin user management.
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import get_jwt_identity, get_jwt
from marshmallow import ValidationError, Schema, fields

from app.extensions import db
from app.models.user import User
from app.middleware import jwt_required_cookie, roles_required
from app.utils.validators import validate_non_empty_string, validate_phone

from app.services.demo import DEMO_LOCKED_MESSAGE, is_demo_user

users_bp = Blueprint("users", __name__, url_prefix="/api/v1/users")


class ProfileUpdateSchema(Schema):
    first_name = fields.Str(load_default=None)
    last_name = fields.Str(load_default=None)
    phone = fields.Str(load_default=None)


@users_bp.get("/profile")
@jwt_required_cookie
def get_profile():
    user = User.query.get_or_404(get_jwt_identity())
    return jsonify(_user_dict(user)), 200


@users_bp.patch("/profile")
@jwt_required_cookie
def update_profile():
    schema = ProfileUpdateSchema()
    try:
        data = schema.load(request.get_json(silent=True) or {}, partial=True)
    except ValidationError as err:
        return jsonify({"errors": err.messages}), 422

    user = User.query.get_or_404(get_jwt_identity())
    if is_demo_user(user):
        return jsonify({"error": DEMO_LOCKED_MESSAGE, "code": "demo_account"}), 403
    if data.get("first_name"):
        user.first_name = validate_non_empty_string(data["first_name"], 50)
    if data.get("last_name"):
        user.last_name = validate_non_empty_string(data["last_name"], 50)
    if data.get("phone"):
        user.phone = validate_phone(data["phone"])

    db.session.commit()
    return jsonify(_user_dict(user)), 200


# ---------------------------------------------------------------------------
# Admin-only
# ---------------------------------------------------------------------------

@users_bp.get("/")
@roles_required("admin")
def list_users():
    page = request.args.get("page", 1, type=int)
    per_page = min(request.args.get("per_page", 20, type=int), 100)
    paginated = User.query.filter_by(deleted_at=None).order_by(
        User.created_at.desc()
    ).paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        "users": [_user_dict(u) for u in paginated.items],
        "total": paginated.total,
        "pages": paginated.pages,
        "page": page,
    }), 200


@users_bp.delete("/<string:user_id>")
@roles_required("admin")
def soft_delete_user(user_id: str):
    user = User.query.filter_by(id=user_id, deleted_at=None).first_or_404()
    from datetime import datetime, timezone
    user.deleted_at = datetime.now(timezone.utc)
    db.session.commit()
    return jsonify({"message": "User account deleted."}), 200


def _user_dict(u: User) -> dict:
    return {
        "id": str(u.id),
        "email": u.email,
        "first_name": u.first_name,
        "last_name": u.last_name,
        "phone": u.phone,
        "role": u.role.value,
        "is_email_verified": u.is_email_verified,
        "totp_enabled": u.totp_enabled,
        "created_at": u.created_at.isoformat() if u.created_at else None,
        "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
    }
