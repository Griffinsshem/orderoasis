"""
models/restaurant.py — Restaurant Database Model
-------------------------------------------------
Defines the restaurants table. A restaurant belongs to one owner (User)
and has many menu items and orders.
"""

from datetime import datetime, timezone
from app.extensions import db


class Restaurant(db.Model):
    __tablename__ = "restaurants"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)

    owner_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=True)
    phone_number = db.Column(db.String(20), nullable=True)
    email = db.Column(db.String(254), nullable=True)

    address_line1 = db.Column(db.String(255), nullable=False)
    address_line2 = db.Column(db.String(255), nullable=True)
    city = db.Column(db.String(100), nullable=False)
    country = db.Column(db.String(100), nullable=False, default="Kenya")

    logo_url = db.Column(db.String(500), nullable=True)
    cover_image_url = db.Column(db.String(500), nullable=True)

    cuisine_type = db.Column(db.String(100), nullable=True)

    minimum_order_cents = db.Column(db.Integer, nullable=False, default=0)

    delivery_fee_cents = db.Column(db.Integer, nullable=False, default=0)

    estimated_delivery_minutes = db.Column(db.Integer, nullable=False, default=30)

    is_active = db.Column(db.Boolean, nullable=False, default=True)
    is_open = db.Column(db.Boolean, nullable=False, default=False)

    is_approved = db.Column(db.Boolean, nullable=False, default=False)

    average_rating = db.Column(db.Numeric(3, 2), nullable=False, default=0.00)
    total_reviews = db.Column(db.Integer, nullable=False, default=0)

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

    owner = db.relationship("User", back_populates="restaurant")

    menu_items = db.relationship(
        "MenuItem",
        back_populates="restaurant",
        lazy="dynamic",
        cascade="all, delete-orphan"
    )

    orders = db.relationship(
        "Order",
        back_populates="restaurant",
        lazy="dynamic"
    )

    @property
    def minimum_order(self) -> float:
        """Return minimum order in human-readable KES (not cents)."""
        return self.minimum_order_cents / 100

    @property
    def delivery_fee(self) -> float:
        """Return delivery fee in KES."""
        return self.delivery_fee_cents / 100

    def __repr__(self) -> str:
        return f"<Restaurant id={self.id} name={self.name} approved={self.is_approved}>"

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "phone_number": self.phone_number,
            "email": self.email,
            "address_line1": self.address_line1,
            "city": self.city,
            "country": self.country,
            "logo_url": self.logo_url,
            "cover_image_url": self.cover_image_url,
            "cuisine_type": self.cuisine_type,
            "minimum_order": self.minimum_order,
            "delivery_fee": self.delivery_fee,
            "estimated_delivery_minutes": self.estimated_delivery_minutes,
            "is_active": self.is_active,
            "is_open": self.is_open,
            "is_approved": self.is_approved,
            "average_rating": float(self.average_rating),
            "total_reviews": self.total_reviews,
            "created_at": self.created_at.isoformat(),
        }
