"""
services/auth_service.py — Authentication Business Logic
---------------------------------------------------------
All auth logic lives HERE — routes only handle HTTP concerns.
This separation means we can test all auth logic without HTTP.
"""

from datetime import datetime, timezone, timedelta
from flask import current_app
from flask_jwt_extended import create_access_token, create_refresh_token
from app.extensions import db
from app.models.user import User, UserRole
from app.utils.security import (
    generate_secure_token, generate_totp_secret,
    get_totp_uri, generate_qr_code_base64, verify_totp_code,
    sanitize_email
)
from app.utils.logger import get_logger, log_audit_event

logger = get_logger(__name__)


class AuthError(Exception):
    """
    Custom exception for auth failures.
    Carries an HTTP status code so routes can return the right response.
    """
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


class AuthService:

    @staticmethod
    def register(data: dict) -> User:
        """
        Create a new user account.

        Steps:
          1. Normalize email
          2. Check for duplicate email
          3. Create user with hashed password
          4. Generate email verification token
          5. Save to DB
          6. Audit log

        Args:
            data: Validated data from RegisterSchema

        Returns:
            Newly created User object

        Raises:
            AuthError: If email already exists
        """
        email = sanitize_email(data["email"])

        existing = User.query.filter_by(email=email).first()
        if existing:
            raise AuthError("An account with this email already exists.", 409)

        user = User()
        user.email = email
        user.full_name = data["full_name"].strip()
        user.phone_number = data.get("phone_number")
        user.role = data.get("role", UserRole.CUSTOMER)

        # triggers the @password.setter which bcrypt-hashes it
        user.password = data["password"]

        # Generate email verification token
        user.email_verification_token = generate_secure_token(32)
        user.is_email_verified = False

        db.session.add(user)
        db.session.commit()

        log_audit_event("user.registered", user_id=user.id, details={"email": email, "role": user.role})
        logger.info(f"New user registered: id={user.id} role={user.role}")

        return user


    @staticmethod
    def login(data: dict, ip_address: str = None) -> dict:
        """
        Authenticate a user and return JWT tokens.

        Steps:
          1. Find user by email
          2. Check account is active and not locked
          3. Verify password
          4. Check 2FA if enabled
          5. Reset failed login counter
          6. Generate access + refresh tokens
          7. Audit log

        Args:
            data:       Validated data from LoginSchema
            ip_address: Caller IP for audit logging

        Returns:
            dict with access_token, refresh_token, and user data

        Raises:
            AuthError: For any authentication failure (vague messages to prevent enumeration)
        """
        email = sanitize_email(data["email"])
        password = data["password"]
        totp_code = data.get("totp_code")

        GENERIC_ERROR = "Invalid email or password."

        user = User.query.filter_by(email=email).first()

        if not user:
            from app.utils.security import verify_password
            verify_password("fake", "$2b$12$fakehashfakehashfakehashfakehashfakehashfakeh")
            raise AuthError(GENERIC_ERROR, 401)

        if not user.is_active:
            raise AuthError("This account has been deactivated. Please contact support.", 403)

        if user.is_locked():
            raise AuthError("Account temporarily locked due to too many failed attempts. Try again in 30 minutes.", 423)

        if not user.check_password(password):
            user.increment_failed_login()
            db.session.commit()
            log_audit_event("user.failed_login", user_id=user.id, details={"ip": ip_address})
            raise AuthError(GENERIC_ERROR, 401)

        if user.is_2fa_enabled:
            if not totp_code:
                raise AuthError("2FA code required.", 401)
            if not verify_totp_code(user.totp_secret, totp_code):
                log_audit_event("user.failed_2fa", user_id=user.id, details={"ip": ip_address})
                raise AuthError("Invalid 2FA code.", 401)

        user.reset_failed_login()
        user.last_login_at = datetime.now(timezone.utc)
        user.last_login_ip = ip_address
        db.session.commit()

        access_token  = create_access_token(
            identity=str(user.id),
            additional_claims={"role": user.role}
        )
        refresh_token = create_refresh_token(identity=str(user.id))

        log_audit_event("user.login", user_id=user.id, details={"ip": ip_address})

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "user": user.to_dict()
        }


    @staticmethod
    def refresh_access_token(user_id: int) -> str:
        """
        Issue a new access token using a valid refresh token.
        Called by POST /api/auth/refresh.

        Args:
            user_id: From the verified refresh token identity

        Returns:
            New access token string

        Raises:
            AuthError: If user no longer exists or is deactivated
        """
        user = User.query.get(user_id)
        if not user or not user.is_active:
            raise AuthError("User not found or deactivated.", 401)

        access_token = create_access_token(
            identity=str(user.id),
            additional_claims={"role": user.role}
        )
        return access_token


    @staticmethod
    def verify_email(token: str) -> User:
        """
        Mark a user email as verified using the token from their email link.

        Args:
            token: The token from the verification URL

        Returns:
            The verified User

        Raises:
            AuthError: If token is invalid or already used
        """
        user = User.query.filter_by(email_verification_token=token).first()
        if not user:
            raise AuthError("Invalid or expired verification link.", 400)

        if user.is_email_verified:
            raise AuthError("Email already verified.", 400)

        user.is_email_verified = True
        user.email_verification_token = None   # Invalidate token after use
        db.session.commit()

        log_audit_event("user.email_verified", user_id=user.id)
        return user


    @staticmethod
    def request_password_reset(email: str) -> str:
        """
        Generate a password reset token and return it.
        (Caller — email_service — sends the email.)

        Always returns success message even if email not found —
        prevents user enumeration attacks.

        Args:
            email: Email address requesting reset

        Returns:
            Reset token (or None if user not found — caller handles both)
        """
        email = sanitize_email(email)
        user = User.query.filter_by(email=email).first()

        if not user:
            return None   # Caller returns same success message regardless

        token = generate_secure_token(32)
        user.password_reset_token = token
        user.password_reset_expires = datetime.now(timezone.utc) + timedelta(hours=1)
        db.session.commit()

        log_audit_event("user.password_reset_requested", user_id=user.id)
        return token

    @staticmethod
    def reset_password(token: str, new_password: str) -> User:
        """
        Reset a user password using a valid reset token.

        Args:
            token:        The reset token from the email link
            new_password: The new plain-text password (already strength-validated)

        Returns:
            The updated User

        Raises:
            AuthError: If token invalid or expired
        """
        user = User.query.filter_by(password_reset_token=token).first()

        if not user:
            raise AuthError("Invalid or expired reset link.", 400)

        if user.password_reset_expires < datetime.now(timezone.utc):
            raise AuthError("Reset link has expired. Please request a new one.", 400)

        user.password = new_password          # Triggers bcrypt hashing
        user.password_reset_token = None      # Invalidate token
        user.password_reset_expires = None
        db.session.commit()

        log_audit_event("user.password_reset", user_id=user.id)
        return user


    @staticmethod
    def setup_2fa(user_id: int) -> dict:
        """
        Generate a new TOTP secret and QR code for a user to scan.
        2FA is NOT enabled until the user verifies a code (confirm_2fa).

        Returns:
            dict with qr_code (base64 PNG) and secret (for manual entry)
        """
        user = User.query.get(user_id)
        if not user:
            raise AuthError("User not found.", 404)

        secret = generate_totp_secret()
        uri    = get_totp_uri(secret, user.email)
        qr     = generate_qr_code_base64(uri)

        # Store secret temporarily — not activated until verify
        user.totp_secret = secret
        db.session.commit()

        return {"qr_code": qr, "secret": secret}

    @staticmethod
    def confirm_2fa(user_id: int, totp_code: str) -> User:
        """
        Verify the first TOTP code to confirm 2FA setup is working.
        Only after this succeeds do we mark is_2fa_enabled = True.

        Args:
            user_id:   The user enabling 2FA
            totp_code: 6-digit code from their authenticator app

        Returns:
            Updated User with is_2fa_enabled = True

        Raises:
            AuthError: If code is wrong
        """
        user = User.query.get(user_id)
        if not user or not user.totp_secret:
            raise AuthError("2FA setup not initiated.", 400)

        if not verify_totp_code(user.totp_secret, totp_code):
            raise AuthError("Invalid 2FA code. Please try again.", 400)

        user.is_2fa_enabled = True
        db.session.commit()

        log_audit_event("user.2fa_enabled", user_id=user.id)
        return user

    @staticmethod
    def disable_2fa(user_id: int, password: str) -> User:
        """
        Disable 2FA — requires password confirmation for security.

        Args:
            user_id:  The user disabling 2FA
            password: Their current password (must verify before disabling)

        Returns:
            Updated User with is_2fa_enabled = False
        """
        user = User.query.get(user_id)
        if not user:
            raise AuthError("User not found.", 404)

        if not user.check_password(password):
            raise AuthError("Incorrect password.", 401)

        user.is_2fa_enabled = False
        user.totp_secret = None
        db.session.commit()

        log_audit_event("user.2fa_disabled", user_id=user.id)
        return user
