"""
Authentication blueprint — register, login, 2FA, logout, /me, password management.
JWTs live in httpOnly cookies; never sent to localStorage.
"""
import logging
from datetime import datetime, timezone

from flask import Blueprint, request, jsonify, make_response, current_app
from flask_jwt_extended import (
    verify_jwt_in_request,
    get_jwt,
    get_jwt_identity,
    create_access_token,
    get_csrf_token,
)
from marshmallow import ValidationError

from app.schemas import (
    RegisterSchema,
    LoginSchema,
    TOTPVerifySchema,
    PasswordChangeSchema,
    PasswordResetRequestSchema,
    PasswordResetSchema,
)
from app.services import (
    AuthError,
    register_user,
    verify_email,
    authenticate_user,
    verify_totp,
    setup_totp,
    enable_totp,
    issue_tokens,
    blocklist_jti,
    request_password_reset,
    reset_password,
    check_reset_token,
    resend_verification,
)
from app.extensions import db, limiter
from app.middleware import jwt_required_cookie, login_limit, register_limit, password_reset_limit
from app.services.demo import DEMO_LOCKED_MESSAGE, SLOTS as DEMO_SLOTS, find_demo_user, is_demo_user
from app.models.user import User

auth_bp = Blueprint("auth", __name__, url_prefix="/api/v1/auth")
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _set_auth_cookies(response, tokens: dict) -> None:
    """Write JWT tokens into httpOnly, Secure, SameSite=Lax cookies."""
    secure = True  # always Secure in prod; Flask's SESSION_COOKIE_SECURE handles dev
    response.set_cookie(
        "access_token_cookie",
        tokens["access_token"],
        httponly=True,
        secure=secure,
        samesite="Lax",
        max_age=15 * 60,  # 15 minutes
        path="/",
    )
    response.set_cookie(
        "refresh_token_cookie",
        tokens["refresh_token"],
        httponly=True,
        secure=secure,
        samesite="Lax",
        max_age=30 * 24 * 60 * 60,  # 30 days
        path="/api/v1/auth/refresh",
    )
    # Double-submit CSRF tokens: readable by the frontend, which echoes them
    # back in the X-CSRF-TOKEN header on state-changing requests.
    response.set_cookie(
        "csrf_access_token", get_csrf_token(tokens["access_token"]),
        httponly=False, secure=secure, samesite="Lax", max_age=15 * 60, path="/",
    )
    response.set_cookie(
        "csrf_refresh_token", get_csrf_token(tokens["refresh_token"]),
        httponly=False, secure=secure, samesite="Lax", max_age=30 * 24 * 60 * 60, path="/",
    )


def _clear_auth_cookies(response) -> None:
    response.set_cookie("access_token_cookie", "", max_age=0, path="/")
    response.set_cookie("refresh_token_cookie", "", max_age=0, path="/api/v1/auth/refresh")
    response.set_cookie("csrf_access_token", "", max_age=0, path="/")
    response.set_cookie("csrf_refresh_token", "", max_age=0, path="/")


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@auth_bp.post("/register")
@register_limit
def register():
    schema = RegisterSchema()
    try:
        data = schema.load(request.get_json(silent=True) or {})
    except ValidationError as err:
        return jsonify({"errors": err.messages}), 422

    try:
        user = register_user(
            email=data["email"],
            password=data["password"],
            first_name=data["first_name"],
            last_name=data["last_name"],
            phone=data.get("phone"),
        )
    except AuthError as exc:
        return jsonify({"error": str(exc)}), exc.status_code

    required = current_app.config.get("REQUIRE_EMAIL_VERIFICATION", True)
    return jsonify({
        "message": (
            "Account created. Please check your email to verify your account."
            if required else "Account created. You can sign in now."
        ),
        "email_verification_required": required,
        "user_id": str(user.id),
    }), 201


@auth_bp.get("/verify-email")
def verify_email_route():
    token = request.args.get("token", "")
    try:
        user = verify_email(token)
    except AuthError as exc:
        body = {"error": str(exc)}
        if exc.code:
            body["code"] = exc.code
        return jsonify(body), exc.status_code
    return jsonify({"message": "Email verified successfully.", "email": user.email}), 200


@auth_bp.post("/resend-verification")
@password_reset_limit
def resend_verification_route():
    schema = PasswordResetRequestSchema()
    try:
        data = schema.load(request.get_json(silent=True) or {})
    except ValidationError as err:
        return jsonify({"errors": err.messages}), 422
    resend_verification(data["email"])
    # Same answer whether or not the account exists (prevents email enumeration).
    return jsonify({"message": "If that account needs verifying, a new link has been sent."}), 200


@auth_bp.post("/login")
@login_limit
def login():
    schema = LoginSchema()
    try:
        data = schema.load(request.get_json(silent=True) or {})
    except ValidationError as err:
        return jsonify({"errors": err.messages}), 422

    try:
        user, requires_2fa = authenticate_user(data["email"], data["password"])
    except AuthError as exc:
        body = {"error": str(exc)}
        if exc.code:
            body["code"] = exc.code
        return jsonify(body), exc.status_code

    if requires_2fa:
        # Issue a short-lived "pending 2FA" token (no role in claims)
        pending_token = create_access_token(
            identity=str(user.id),
            additional_claims={"pending_2fa": True},
            expires_delta=__import__("datetime").timedelta(minutes=5),
        )
        resp = make_response(jsonify({"requires_2fa": True}), 200)
        resp.set_cookie(
            "pending_2fa_token",
            pending_token,
            httponly=True,
            secure=True,
            samesite="Lax",
            max_age=5 * 60,
            path="/api/v1/auth/2fa/verify",
        )
        return resp

    tokens = issue_tokens(user)
    resp = make_response(jsonify({"message": "Login successful.", "user": {
        "id": str(user.id),
        "email": user.email,
        "first_name": user.first_name,
        "role": user.role.value,
    }}), 200)
    _set_auth_cookies(resp, tokens)
    return resp


@auth_bp.post("/demo-login")
@limiter.limit("3 per minute")
@limiter.limit("20 per hour")
def demo_login():
    """Sign in as a shared demo account. The browser only names a slot; it never sends a password."""
    body = request.get_json(silent=True)
    slot = body.get("role") if isinstance(body, dict) else None
    if not isinstance(slot, str) or slot not in DEMO_SLOTS:
        return jsonify({"error": "Choose a demo role: customer or owner."}), 422

    user = find_demo_user(slot)
    if user is None:
        # Same answer whether the feature is off, unset or misconfigured
        return jsonify({"error": "The demo is not available right now."}), 404

    logger.info("Demo login: slot=%s ip=%s", slot, request.remote_addr)
    user.last_login_at = datetime.now(timezone.utc)
    db.session.commit()

    tokens = issue_tokens(user)
    resp = make_response(jsonify({"message": "Demo login successful.", "user": {
        "id": str(user.id),
        "email": user.email,
        "first_name": user.first_name,
        "role": user.role.value,
    }}), 200)
    _set_auth_cookies(resp, tokens)
    return resp


@auth_bp.post("/2fa/verify")
def verify_2fa():
    # Read pending token from cookie
    pending_token = request.cookies.get("pending_2fa_token")
    if not pending_token:
        return jsonify({"error": "No pending 2FA session found."}), 401

    try:
        from flask_jwt_extended import decode_token
        decoded = decode_token(pending_token)
    except Exception:
        return jsonify({"error": "Invalid or expired 2FA session."}), 401

    if not decoded.get("pending_2fa"):
        return jsonify({"error": "Invalid token type."}), 401

    schema = TOTPVerifySchema()
    try:
        data = schema.load(request.get_json(silent=True) or {})
    except ValidationError as err:
        return jsonify({"errors": err.messages}), 422

    user_id = decoded["sub"]
    if not verify_totp(user_id, data["code"]):
        return jsonify({"error": "Invalid or expired TOTP code."}), 401

    user = User.query.get(user_id)
    tokens = issue_tokens(user)
    resp = make_response(jsonify({"message": "2FA verified."}), 200)
    _set_auth_cookies(resp, tokens)
    resp.set_cookie("pending_2fa_token", "", max_age=0, path="/api/v1/auth/2fa/verify")
    return resp


def _demo_blocked(user_id):
    """403 response when the signed-in user is a shared demo account, else None."""
    if is_demo_user(User.query.get(user_id)):
        return jsonify({"error": DEMO_LOCKED_MESSAGE, "code": "demo_account"}), 403
    return None


@auth_bp.post("/2fa/setup")
@jwt_required_cookie
def setup_2fa():
    user_id = get_jwt_identity()
    if (blocked := _demo_blocked(user_id)):
        return blocked
    try:
        uri = setup_totp(user_id)
    except AuthError as exc:
        return jsonify({"error": str(exc)}), exc.status_code
    return jsonify({"otpauth_uri": uri}), 200


@auth_bp.post("/2fa/enable")
@jwt_required_cookie
def enable_2fa():
    schema = TOTPVerifySchema()
    try:
        data = schema.load(request.get_json(silent=True) or {})
    except ValidationError as err:
        return jsonify({"errors": err.messages}), 422
    user_id = get_jwt_identity()
    if (blocked := _demo_blocked(user_id)):
        return blocked
    try:
        enable_totp(user_id, data["code"])
    except AuthError as exc:
        return jsonify({"error": str(exc)}), exc.status_code
    return jsonify({"message": "Two-factor authentication enabled."}), 200


@auth_bp.post("/refresh")
def refresh():
    try:
        verify_jwt_in_request(locations=["cookies"], refresh=True)
    except Exception:
        return jsonify({"error": "Invalid or expired refresh token."}), 401

    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    if not user or user.deleted_at:
        return jsonify({"error": "User not found."}), 404

    tokens = issue_tokens(user)
    resp = make_response(jsonify({"message": "Tokens refreshed."}), 200)
    _set_auth_cookies(resp, tokens)
    return resp


@auth_bp.post("/logout")
def logout():
    """
    Always succeeds. If the access token is still valid it is revoked; if it has
    already expired (15 min lifetime) there is nothing to revoke, but the cookies
    must still be cleared so the user can actually sign out.
    """
    try:
        verify_jwt_in_request(optional=True)
        jwt_data = get_jwt()
        if jwt_data:
            blocklist_jti(jwt_data.get("jti"), jwt_data.get("exp", 0))
    except Exception:
        pass

    resp = make_response(jsonify({"message": "Logged out successfully."}), 200)
    _clear_auth_cookies(resp)
    return resp


@auth_bp.get("/me")
@jwt_required_cookie
def me():
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    if not user or user.deleted_at:
        return jsonify({"error": "User not found."}), 404
    return jsonify({
        "id": str(user.id),
        "email": user.email,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "phone": user.phone,
        "role": user.role.value,
        "is_email_verified": user.is_email_verified,
        "totp_enabled": user.totp_enabled,
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }), 200


@auth_bp.post("/password/change")
@jwt_required_cookie
def change_password():
    schema = PasswordChangeSchema()
    try:
        data = schema.load(request.get_json(silent=True) or {})
    except ValidationError as err:
        return jsonify({"errors": err.messages}), 422

    user_id = get_jwt_identity()
    if (blocked := _demo_blocked(user_id)):
        return blocked
    user = User.query.get(user_id)
    if not user or not user.check_password(data["current_password"]):
        return jsonify({"error": "Current password is incorrect."}), 400

    user.set_password(data["new_password"])
    from app.extensions import db
    db.session.commit()
    return jsonify({"message": "Password changed successfully."}), 200


@auth_bp.post("/password/reset-request")
@password_reset_limit
def password_reset_request():
    schema = PasswordResetRequestSchema()
    try:
        data = schema.load(request.get_json(silent=True) or {})
    except ValidationError as err:
        return jsonify({"errors": err.messages}), 422
    request_password_reset(data["email"])
    # Always return 200 to prevent email enumeration
    return jsonify({"message": "If an account exists with that email, a reset link has been sent."}), 200


@auth_bp.get("/password/reset-check")
@password_reset_limit
def password_reset_check():
    """Tell the reset page whether a link is still usable, without changing anything."""
    try:
        check_reset_token(request.args.get("token", ""))
    except AuthError as exc:
        return jsonify({"error": str(exc)}), exc.status_code
    return jsonify({"message": "ok"}), 200


@auth_bp.post("/password/reset")
@password_reset_limit
def password_reset():
    schema = PasswordResetSchema()
    try:
        data = schema.load(request.get_json(silent=True) or {})
    except ValidationError as err:
        return jsonify({"errors": err.messages}), 422
    try:
        reset_password(data["token"], data["new_password"])
    except AuthError as exc:
        return jsonify({"error": str(exc)}), exc.status_code
    return jsonify({"message": "Password reset successfully. Please log in."}), 200
