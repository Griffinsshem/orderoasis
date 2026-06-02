"""
middleware/auth_middleware.py — Authentication & Authorization Decorators
-------------------------------------------------------------------------
Custom decorators used on routes to enforce:
  - Authentication (valid JWT required)
  - Role-based access control (only admins, only restaurant owners, etc.)
  - Resource ownership (can only edit YOUR restaurant, YOUR orders)

Usage on routes:
    @jwt_required()
    @require_role("admin")
    def admin_only_endpoint():
        ...

    @jwt_required()
    @require_roles("admin", "restaurant_owner")
    def multi_role_endpoint():
        ...
"""

from functools import wraps
from flask import jsonify
from flask_jwt_extended import get_jwt, get_jwt_identity
from app.utils.logger import get_logger

logger = get_logger(__name__)


def require_role(*roles: str):
    """
    Decorator that restricts a route to users with specific roles.

    Must be used AFTER @jwt_required() so the JWT is already verified.

    Args:
        *roles: One or more allowed role strings
                e.g. require_role("admin")
                     require_role("admin", "restaurant_owner")

    Usage:
        @app.route("/admin/users")
        @jwt_required()
        @require_role("admin")
        def admin_users():
            ...

    Returns 403 if the authenticated user does not have one of the roles.
    """
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            claims = get_jwt()
            user_role = claims.get("role", "")

            if user_role not in roles:
                logger.warning(
                    f"Unauthorized access attempt: user_id={get_jwt_identity()} "
                    f"role={user_role} required={roles}"
                )
                return jsonify({
                    "error": "forbidden",
                    "message": f"Access denied. Required role: {' or '.join(roles)}."
                }), 403

            return fn(*args, **kwargs)
        return wrapper
    return decorator


def require_verified_email():
    """
    Decorator that requires the user to have a verified email.
    Used on sensitive actions like placing orders or adding restaurants.

    Must be used AFTER @jwt_required().

    Usage:
        @app.route("/api/orders", methods=["POST"])
        @jwt_required()
        @require_verified_email()
        def place_order():
            ...
    """
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            from app.models.user import User
            user_id = int(get_jwt_identity())
            user = User.query.get(user_id)

            if not user:
                return jsonify({"error": "not_found", "message": "User not found."}), 404

            if not user.is_email_verified:
                return jsonify({
                    "error": "email_not_verified",
                    "message": "Please verify your email address before performing this action."
                }), 403

            return fn(*args, **kwargs)
        return wrapper
    return decorator


def get_current_user():
    """
    Helper — fetch the full User object for the currently authenticated user.
    Call this inside any @jwt_required() route.

    Returns:
        User object or None if not found
    """
    from app.models.user import User
    user_id = get_jwt_identity()
    if not user_id:
        return None
    return User.query.get(int(user_id))
