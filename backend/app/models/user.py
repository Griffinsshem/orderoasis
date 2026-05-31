"""
models/user.py — User Database Model
--------------------------------------
Defines the users table schema using SQLAlchemy ORM.
Security principles applied here:
  - Passwords are NEVER stored plain — only bcrypt hashes
  - 2FA secrets stored separately (can be encrypted at rest)
  - Role-based access control (customer, restaurant_owner, admin)
  - Soft deletes — users are deactivated, never hard deleted
  - All timestamps in UTC
"""

from datetime import datetime, timezone
from app.extensions import db
from app.utils.security import hash_password, verify_password


class UserRole:
    CUSTOMER         = "customer"          
    RESTAURANT_OWNER = "restaurant_owner"  
    ADMIN            = "admin"             

    ALL = [CUSTOMER, RESTAURANT_OWNER, ADMIN]


class User(db.Model):
    """
    SQLAlchemy model for the users table.

    db.Model is the base class that gives us:
      - Automatic table creation via migrations
      - Query API (User.query.filter_by(...))
      - Relationship definitions (orders, restaurant, etc.)
    """

    __tablename__ = "users"

    id = db.Column(
        db.Integer,
        primary_key=True,
        autoincrement=True
    )

    email = db.Column(
        db.String(254),     
        unique=True,
        nullable=False,
        index=True        
    )

    full_name = db.Column(
        db.String(100),
        nullable=False
    )

    phone_number = db.Column(
        db.String(20),
        nullable=True,      
        unique=True
    )

    _password_hash = db.Column(
        "password_hash",     
        db.String(255),
        nullable=False
    )

    role = db.Column(
        db.String(20),
        nullable=False,
        default=UserRole.CUSTOMER  
    )

    is_active = db.Column(db.Boolean, nullable=False, default=True)

    is_email_verified = db.Column(db.Boolean, nullable=False, default=False)

    email_verification_token = db.Column(db.String(128), nullable=True)

    password_reset_token = db.Column(db.String(128), nullable=True, index=True)

    password_reset_expires = db.Column(db.DateTime, nullable=True)

    is_2fa_enabled = db.Column(db.Boolean, nullable=False, default=False)

    totp_secret = db.Column(db.String(64), nullable=True)

    failed_login_attempts = db.Column(db.Integer, nullable=False, default=0)

    locked_until = db.Column(db.DateTime, nullable=True)

    last_login_at = db.Column(db.DateTime, nullable=True)
    last_login_ip = db.Column(db.String(45), nullable=True)  

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc)
    )

    orders = db.relationship(
        "Order",
        back_populates="user",
        lazy="dynamic",
        cascade="all, delete-orphan"
    )

    restaurant = db.relationship(
        "Restaurant",
        back_populates="owner",
        uselist=False,   
        lazy="select"
    )

    @property
    def password(self):
        """
        Block direct reading of the password hash.
        If any code accidentally does `user.password`, it gets an error
        instead of the hash — prevents accidental hash exposure.
        """
        raise AttributeError("Password is write-only. Use verify_password() instead.")

    @password.setter
    def password(self, plain_password: str):
        """
        Setting user.password = "MySecret@123" automatically hashes it.
        The hash is stored in _password_hash column.
        Plain text is never saved anywhere.
        """
        self._password_hash = hash_password(plain_password)

    def check_password(self, plain_password: str) -> bool:
        """
        Verify a login attempt password against the stored hash.

        Returns:
            True if password matches, False otherwise
        """
        return verify_password(plain_password, self._password_hash)

    # ── ROLE HELPERS ──
    @property
    def is_admin(self) -> bool:
        return self.role == UserRole.ADMIN

    @property
    def is_restaurant_owner(self) -> bool:
        return self.role == UserRole.RESTAURANT_OWNER

    @property
    def is_customer(self) -> bool:
        return self.role == UserRole.CUSTOMER

    def is_locked(self) -> bool:
        """Check if account is temporarily locked due to failed logins."""
        if self.locked_until is None:
            return False
        return datetime.now(timezone.utc) < self.locked_until.replace(tzinfo=timezone.utc)

    def increment_failed_login(self):
        """
        Increment failed login counter.
        Lock account for 30 minutes after 5 consecutive failures.
        """
        self.failed_login_attempts += 1
        if self.failed_login_attempts >= 5:
            from datetime import timedelta
            self.locked_until = datetime.now(timezone.utc) + timedelta(minutes=30)

    def reset_failed_login(self):
        """Reset counter on successful login."""
        self.failed_login_attempts = 0
        self.locked_until = None

    # ── STRING REPRESENTATION ──
    def __repr__(self) -> str:
        """Shown in logs and debug output — never include sensitive fields."""
        return f"<User id={self.id} email={self.email} role={self.role}>"

    def to_dict(self) -> dict:
        """
        Safe serialization for API responses.
        NEVER include password_hash, totp_secret, or reset tokens here.
        """
        return {
            "id": self.id,
            "email": self.email,
            "full_name": self.full_name,
            "phone_number": self.phone_number,
            "role": self.role,
            "is_active": self.is_active,
            "is_email_verified": self.is_email_verified,
            "is_2fa_enabled": self.is_2fa_enabled,
            "last_login_at": self.last_login_at.isoformat() if self.last_login_at else None,
            "created_at": self.created_at.isoformat(),
        }
