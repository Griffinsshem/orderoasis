"""
Restaurant model — multi-tenant, owner-scoped, soft-deleted.
"""
import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Column, String, Boolean, DateTime, Numeric, Integer, Text, ForeignKey
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship

from app.extensions import db


class Restaurant(db.Model):
    __tablename__ = "restaurants"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    owner_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)

    name = Column(String(200), nullable=False)
    slug = Column(String(220), unique=True, nullable=False, index=True)
    description = Column(Text, nullable=True)
    cuisine_type = Column(String(100), nullable=True)
    image_url = Column(String(500), nullable=True)
    banner_url = Column(String(500), nullable=True)

    # Location
    address = Column(String(500), nullable=False)
    city = Column(String(100), nullable=False)
    latitude = Column(Numeric(10, 8), nullable=True)
    longitude = Column(Numeric(11, 8), nullable=True)
    delivery_radius_km = Column(Numeric(5, 2), default=10.0, nullable=False)

    # Operations
    is_open = Column(Boolean, default=False, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    min_order_amount = Column(Numeric(10, 2), default=0.00, nullable=False)
    delivery_fee = Column(Numeric(10, 2), default=2.50, nullable=False)
    estimated_delivery_minutes = Column(Integer, default=30, nullable=False)

    # Rating (denormalized for performance)
    rating = Column(Numeric(3, 2), default=0.00, nullable=False)
    review_count = Column(Integer, default=0, nullable=False)

    # Opening hours stored as JSON: {"monday": {"open": "08:00", "close": "22:00"}, ...}
    opening_hours = Column(JSONB, nullable=True)

    # Soft delete
    deleted_at = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    owner = relationship("User", back_populates="restaurants")
    menu_items = relationship("MenuItem", back_populates="restaurant", cascade="all, delete-orphan")
    orders = relationship("Order", back_populates="restaurant")
    reviews = relationship("Review", back_populates="restaurant")

    def soft_delete(self) -> None:
        self.deleted_at = datetime.now(timezone.utc)
        self.is_active = False

    def to_dict(self) -> dict:
        return {
            "id": str(self.id),
            "name": self.name,
            "slug": self.slug,
            "description": self.description,
            "cuisine_type": self.cuisine_type,
            "image_url": self.image_url,
            "banner_url": self.banner_url,
            "address": self.address,
            "city": self.city,
            "latitude": float(self.latitude) if self.latitude else None,
            "longitude": float(self.longitude) if self.longitude else None,
            "delivery_radius_km": float(self.delivery_radius_km),
            "is_open": self.is_open,
            "min_order_amount": float(self.min_order_amount),
            "delivery_fee": float(self.delivery_fee),
            "estimated_delivery_minutes": self.estimated_delivery_minutes,
            "rating": float(self.rating),
            "review_count": self.review_count,
            "opening_hours": self.opening_hours,
            "owner_id": str(self.owner_id),
            "created_at": self.created_at.isoformat(),
        }

    def __repr__(self) -> str:
        return f"<Restaurant {self.name}>"
