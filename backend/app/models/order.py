"""
Order + OrderItem models — price snapshots, status machine, immutable history.
"""
import uuid
from datetime import datetime, timezone
from enum import Enum as PyEnum

from sqlalchemy import (
    Column, String, Boolean, DateTime, Numeric, Integer, Text, ForeignKey, Enum,
    Index, UniqueConstraint
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship

from app.extensions import db


class OrderStatus(PyEnum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    PREPARING = "preparing"
    OUT_FOR_DELIVERY = "out_for_delivery"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"


# Valid status transitions — enforced at the service layer
VALID_TRANSITIONS: dict[str, list[str]] = {
    "pending": ["confirmed", "cancelled"],
    "confirmed": ["preparing", "cancelled"],
    "preparing": ["out_for_delivery", "cancelled"],
    "out_for_delivery": ["delivered"],
    "delivered": ["refunded"],
    "cancelled": [],
    "refunded": [],
}


class Order(db.Model):
    __tablename__ = "orders"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    restaurant_id = Column(
        UUID(as_uuid=True), ForeignKey("restaurants.id"), nullable=False, index=True
    )
    driver_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)

    status = Column(Enum(OrderStatus), nullable=False, default=OrderStatus.PENDING, index=True)

    # Price snapshot — never re-calculate from live prices
    subtotal = Column(Numeric(10, 2), nullable=False)
    delivery_fee = Column(Numeric(10, 2), nullable=False)
    tax = Column(Numeric(10, 2), nullable=False)
    total = Column(Numeric(10, 2), nullable=False)

    # Client-generated key so a retried or double-clicked checkout cannot create two orders
    idempotency_key = Column(String(64), nullable=True)

    # Delivery details
    delivery_address_snapshot = Column(JSONB, nullable=False)  # frozen at checkout
    special_instructions = Column(Text, nullable=True)

    # Payment (Phase 3 — Stripe)
    stripe_payment_intent_id = Column(String(255), nullable=True)
    stripe_charge_id = Column(String(255), nullable=True)
    is_paid = Column(Boolean, default=False, nullable=False)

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
    confirmed_at = Column(DateTime(timezone=True), nullable=True)
    delivered_at = Column(DateTime(timezone=True), nullable=True)
    cancelled_at = Column(DateTime(timezone=True), nullable=True)
    estimated_delivery_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        UniqueConstraint("customer_id", "idempotency_key", name="uq_orders_customer_idempotency_key"),
        Index("ix_orders_customer_created", "customer_id", "created_at"),
    )

    # Relationships
    customer = relationship("User", back_populates="orders", foreign_keys=[customer_id])
    restaurant = relationship("Restaurant", back_populates="orders")
    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")
    review = relationship("Review", back_populates="order", uselist=False)

    def can_transition_to(self, new_status: str) -> bool:
        return new_status in VALID_TRANSITIONS.get(self.status.value, [])

    def to_dict(self) -> dict:
        return {
            "id": str(self.id),
            "customer_id": str(self.customer_id),
            "restaurant_id": str(self.restaurant_id),
            "driver_id": str(self.driver_id) if self.driver_id else None,
            "status": self.status.value,
            "subtotal": float(self.subtotal),
            "delivery_fee": float(self.delivery_fee),
            "tax": float(self.tax),
            "total": float(self.total),
            "delivery_address": self.delivery_address_snapshot,
            "special_instructions": self.special_instructions,
            "is_paid": self.is_paid,
            "items": [item.to_dict() for item in self.items],
            "created_at": self.created_at.isoformat(),
            "estimated_delivery_at": (
                self.estimated_delivery_at.isoformat() if self.estimated_delivery_at else None
            ),
            "delivered_at": self.delivered_at.isoformat() if self.delivered_at else None,
        }

    def __repr__(self) -> str:
        return f"<Order {self.id} [{self.status.value}]>"


class OrderItem(db.Model):
    __tablename__ = "order_items"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    order_id = Column(UUID(as_uuid=True), ForeignKey("orders.id"), nullable=False, index=True)
    menu_item_id = Column(UUID(as_uuid=True), ForeignKey("menu_items.id"), nullable=False)

    # Price snapshot — immutable after order creation
    name_snapshot = Column(String(200), nullable=False)
    price_snapshot = Column(Numeric(10, 2), nullable=False)
    quantity = Column(Integer, nullable=False)
    line_total = Column(Numeric(10, 2), nullable=False)

    special_instructions = Column(Text, nullable=True)

    # Relationships
    order = relationship("Order", back_populates="items")
    menu_item = relationship("MenuItem", back_populates="order_items")

    def to_dict(self) -> dict:
        return {
            "id": str(self.id),
            "menu_item_id": str(self.menu_item_id),
            "name": self.name_snapshot,
            "price": float(self.price_snapshot),
            "quantity": self.quantity,
            "line_total": float(self.line_total),
            "special_instructions": self.special_instructions,
        }

    def __repr__(self) -> str:
        return f"<OrderItem {self.name_snapshot} x{self.quantity}>"
