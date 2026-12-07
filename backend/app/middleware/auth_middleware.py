"""
Auth middleware helpers — decorators for route-level authorization.
"""
from functools import wraps
import logging

from flask import jsonify
from flask_jwt_extended import verify_jwt_in_request, get_jwt, get_jwt_identity

logger = logging.getLogger(__name__)


def _error(msg: str, code: int):
    return jsonify({"error": msg}), code


def jwt_required_cookie(fn):
    """Require a valid JWT stored in an httpOnly cookie."""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            verify_jwt_in_request(locations=["cookies"])
        except Exception as exc:
            return _error("Authentication required.", 401)
        return fn(*args, **kwargs)
    return wrapper


def roles_required(*roles: str):
    """
    Restrict a route to users whose JWT role claim is in `roles`.
    Usage:
        @roles_required("admin", "restaurant_owner")
        def my_view(): ...
    """
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            try:
                verify_jwt_in_request(locations=["cookies"])
            except Exception:
                return _error("Authentication required.", 401)
            claims = get_jwt()
            user_role = claims.get("role", "")
            if user_role not in roles:
                return _error("You do not have permission to perform this action.", 403)
            return fn(*args, **kwargs)
        return wrapper
    return decorator


def owner_or_admin(resource_owner_id_fn):
    """
    Allow access only if the authenticated user is the resource owner OR an admin.
    `resource_owner_id_fn` is a callable that takes route kwargs and returns the owner's UUID str.
    """
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            try:
                verify_jwt_in_request(locations=["cookies"])
            except Exception:
                return _error("Authentication required.", 401)
            claims = get_jwt()
            user_id = get_jwt_identity()
            user_role = claims.get("role", "")
            owner_id = resource_owner_id_fn(**kwargs)
            if user_id != str(owner_id) and user_role != "admin":
                return _error("You do not have permission to perform this action.", 403)
            return fn(*args, **kwargs)
        return wrapper
    return decorator
