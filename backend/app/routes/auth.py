"""
routes/auth.py — Authentication HTTP Endpoints
-----------------------------------------------
Routes only handle HTTP concerns:
  - Parse and validate request body (via schemas)
  - Call the appropriate AuthService method
  - Return JSON responses with correct status codes
  - Never contain business logic
"""

from flask import Blueprint, request, jsonify
from flask_jwt_extended import (
    jwt_required, get_jwt_identity, set_access_cookies,
    set_refresh_cookies, unset_jwt_cookies
)
from marshmallow import ValidationError
from app.services.auth_service import AuthService, AuthError
from app.schemas.auth_schema import (
    RegisterSchema, LoginSchema, PasswordResetRequestSchema,
    PasswordResetSchema, Enable2FASchema, PasswordChangeSchema
)
from app.extensions import limiter
from app.utils.logger import get_logger

logger = get_logger(__name__)

auth_bp = Blueprint("auth", __name__)

register_schema        = RegisterSchema()
login_schema           = LoginSchema()
reset_request_schema   = PasswordResetRequestSchema()
reset_schema           = PasswordResetSchema()
enable_2fa_schema      = Enable2FASchema()
password_change_schema = PasswordChangeSchema()



@auth_bp.route("/register", methods=["POST"])
@limiter.limit("5 per hour")  
def register():
    """
    POST /api/auth/register
    Create a new user account.
    Rate limited: 5 per hour per IP.
    """
    try:
        data = register_schema.load(request.get_json() or {})
    except ValidationError as e:
        return jsonify({"error": "validation_error", "messages": e.messages}), 400

    try:
        user = AuthService.register(data)
    except AuthError as e:
        return jsonify({"error": "registration_failed", "message": e.message}), e.status_code

    return jsonify({
        "message": "Account created successfully. Please check your email to verify your account.",
        "user": user.to_dict()
    }), 201


@auth_bp.route("/login", methods=["POST"])
@limiter.limit("10 per minute;50 per hour")
def login():
    """
    POST /api/auth/login
    Authenticate and receive JWT tokens in httpOnly cookies.
    Rate limited: 10/min, 50/hour per IP.
    """
    try:
        data = login_schema.load(request.get_json() or {})
    except ValidationError as e:
        return jsonify({"error": "validation_error", "messages": e.messages}), 400

    ip = request.headers.get("X-Forwarded-For", request.remote_addr)

    try:
        result = AuthService.login(data, ip_address=ip)
    except AuthError as e:
        return jsonify({"error": "authentication_failed", "message": e.message}), e.status_code

    response = jsonify({
        "message": "Login successful.",
        "user": result["user"]
    })

    set_access_cookies(response, result["access_token"])
    set_refresh_cookies(response, result["refresh_token"])

    return response, 200



@auth_bp.route("/logout", methods=["POST"])
@jwt_required()
def logout():
    """
    POST /api/auth/logout
    Clear JWT cookies. Requires valid access token.
    """
    response = jsonify({"message": "Logged out successfully."})
    unset_jwt_cookies(response)
    return response, 200



@auth_bp.route("/refresh", methods=["POST"])
@jwt_required(refresh=True)   
def refresh():
    """
    POST /api/auth/refresh
    Issue a new access token using the refresh token cookie.
    Called automatically by the frontend when access token expires.
    """
    user_id = int(get_jwt_identity())

    try:
        new_access_token = AuthService.refresh_access_token(user_id)
    except AuthError as e:
        return jsonify({"error": "refresh_failed", "message": e.message}), e.status_code

    response = jsonify({"message": "Token refreshed."})
    set_access_cookies(response, new_access_token)
    return response, 200



@auth_bp.route("/verify-email/<string:token>", methods=["GET"])
def verify_email(token: str):
    """
    GET /api/auth/verify-email/<token>
    Clicked from the verification email link.
    """
    try:
        user = AuthService.verify_email(token)
    except AuthError as e:
        return jsonify({"error": "verification_failed", "message": e.message}), e.status_code

    return jsonify({"message": "Email verified successfully. You can now log in."}), 200


@auth_bp.route("/forgot-password", methods=["POST"])
@limiter.limit("3 per hour")
def forgot_password():
    """
    POST /api/auth/forgot-password
    Send a password reset email.
    Always returns 200 to prevent email enumeration.
    """
    try:
        data = reset_request_schema.load(request.get_json() or {})
    except ValidationError as e:
        return jsonify({"error": "validation_error", "messages": e.messages}), 400

    AuthService.request_password_reset(data["email"])

    return jsonify({
        "message": "If an account with that email exists, a password reset link has been sent."
    }), 200


@auth_bp.route("/reset-password", methods=["POST"])
@limiter.limit("5 per hour")
def reset_password():
    """
    POST /api/auth/reset-password
    Reset password using the token from the email link.
    """
    try:
        data = reset_schema.load(request.get_json() or {})
    except ValidationError as e:
        return jsonify({"error": "validation_error", "messages": e.messages}), 400

    try:
        AuthService.reset_password(data["token"], data["new_password"])
    except AuthError as e:
        return jsonify({"error": "reset_failed", "message": e.message}), e.status_code

    return jsonify({"message": "Password reset successfully. You can now log in."}), 200



@auth_bp.route("/2fa/setup", methods=["POST"])
@jwt_required()
def setup_2fa():
    """
    POST /api/auth/2fa/setup
    Generate QR code for authenticator app setup.
    Requires authentication.
    """
    user_id = int(get_jwt_identity())

    try:
        result = AuthService.setup_2fa(user_id)
    except AuthError as e:
        return jsonify({"error": "setup_failed", "message": e.message}), e.status_code

    return jsonify({
        "message": "Scan the QR code with your authenticator app, then verify with a code.",
        "qr_code": result["qr_code"],
        "secret": result["secret"]   # For manual entry if QR scan fails
    }), 200



@auth_bp.route("/2fa/confirm", methods=["POST"])
@jwt_required()
def confirm_2fa():
    """
    POST /api/auth/2fa/confirm
    Verify first TOTP code to activate 2FA.
    """
    try:
        data = enable_2fa_schema.load(request.get_json() or {})
    except ValidationError as e:
        return jsonify({"error": "validation_error", "messages": e.messages}), 400

    user_id = int(get_jwt_identity())

    try:
        AuthService.confirm_2fa(user_id, data["totp_code"])
    except AuthError as e:
        return jsonify({"error": "confirmation_failed", "message": e.message}), e.status_code

    return jsonify({"message": "2FA enabled successfully. Your account is now more secure."}), 200



@auth_bp.route("/me", methods=["GET"])
@jwt_required()
def get_current_user():
    """
    GET /api/auth/me
    Return the currently authenticated user profile.
    Used by frontend to restore session on page reload.
    """
    from app.models.user import User
    user_id = int(get_jwt_identity())
    user = User.query.get(user_id)

    if not user or not user.is_active:
        return jsonify({"error": "user_not_found", "message": "User not found."}), 404

    return jsonify({"user": user.to_dict()}), 200
