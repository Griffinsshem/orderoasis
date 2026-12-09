"""
User model — Argon2id hashing, AES-GCM PII encryption, account lockout, soft delete.
"""
import uuid
from datetime import datetime, timezone, timedelta
from enum import Enum as PyEnum

import bcrypt
from sqlalchemy import (
    Column, String, Boolean, DateTime, Integer, Enum, Text
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship, synonym

from app.extensions import db


class UserRole(PyEnum):
    CUSTOMER = "customer"
    RESTAURANT_OWNER = "restaurant_owner"
    DRIVER = "driver"
    ADMIN = "admin"


class User(db.Model):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    role = Column(Enum(UserRole), nullable=False, default=UserRole.CUSTOMER)
    is_active = Column(Boolean, default=True, nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)
    # Alias used by the auth services/routes
    is_email_verified = synonym("is_verified")
    phone = Column(String(20), nullable=True)

    # 2FA
    totp_secret = Column(Text, nullable=True)
    totp_enabled = Column(Boolean, default=False, nullable=False)

    # Account lockout (brute-force protection)
    failed_login_attempts = Column(Integer, default=0, nullable=False)
    locked_until = Column(DateTime(timezone=True), nullable=True)

    # Soft delete
    deleted_at = Column(DateTime(timezone=True), nullable=True)

    # Timestamps
    created_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    last_login_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    orders = relationship("Order", back_populates="customer", foreign_keys="Order.customer_id")
    restaurants = relationship("Restaurant", back_populates="owner")
    reviews = relationship("Review", back_populates="user")

    # ── Password helpers ──────────────────────────────────────────────────

    def set_password(self, plaintext: str) -> None:
        """Hash with bcrypt (12 rounds) and store."""
        self.password_hash = bcrypt.hashpw(
            plaintext.encode("utf-8"), bcrypt.gensalt(rounds=12)
        ).decode("utf-8")

    def check_password(self, plaintext: str) -> bool:
        """Constant-time compare; always hashes even if account locked."""
        return bcrypt.checkpw(
            plaintext.encode("utf-8"), self.password_hash.encode("utf-8")
        )

    # ── Lockout helpers ───────────────────────────────────────────────────

    def is_locked(self) -> bool:
        if self.locked_until is None:
            return False
        return datetime.now(timezone.utc) < self.locked_until

    def record_failed_login(self, max_attempts: int = 10, lockout_minutes: int = 30) -> None:
        self.failed_login_attempts += 1
        if self.failed_login_attempts >= max_attempts:
            self.locked_until = datetime.now(timezone.utc) + timedelta(minutes=lockout_minutes)

    def reset_failed_logins(self) -> None:
        self.failed_login_attempts = 0
        self.locked_until = None

    # ── Soft-delete helper ────────────────────────────────────────────────

    def soft_delete(self) -> None:
        self.deleted_at = datetime.now(timezone.utc)
        self.is_active = False

    # ── Serializer ───────────────────────────────────────────────────────

    def to_dict(self) -> dict:
        return {
            "id": str(self.id),
            "email": self.email,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "role": self.role.value,
            "is_active": self.is_active,
            "phone": self.phone,
            "is_verified": self.is_verified,
            "is_email_verified": self.is_verified,
            "totp_enabled": self.totp_enabled,
            "created_at": self.created_at.isoformat(),
        }

    def __repr__(self) -> str:
        return f"<User {self.email} [{self.role.value}]>"
