"""
models/order.py — Order and OrderItem Database Models
------------------------------------------------------
Order: one order placed by a customer at a restaurant.
OrderItem: individual line items within that order.
All money values stored in cents.
"""

from datetime import datetime, timezone
from app.extensions import db


class OrderStatus:
    PENDING    = "pending"      
    CONFIRMED  = "confirmed"    
    PREPARING  = "preparing"    
    READY      = "ready"        
    ON_THE_WAY = "on_the_way"   
    DELIVERED  = "delivered"    
    CANCELLED  = "cancelled"    
    REFUNDED   = "refunded"     

    ALL = [PENDING, CONFIRMED, PREPARING, READY, ON_THE_WAY, DELIVERED, CANCELLED, REFUNDED]
    TERMINAL = [DELIVERED, CANCELLED, REFUNDED]


class Order(db.Model):
    __tablename__ = "orders"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True, 
        index=True
    )
    restaurant_id = db.Column(
        db.Integer,
        db.ForeignKey("restaurants.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    order_number = db.Column(db.String(30), unique=True, nullable=False, index=True)

    status = db.Column(
        db.String(20),
        nullable=False,
        default=OrderStatus.PENDING,
        index=True
    )

    subtotal_cents       = db.Column(db.Integer, nullable=False, default=0)
    delivery_fee_cents   = db.Column(db.Integer, nullable=False, default=0)
    discount_cents       = db.Column(db.Integer, nullable=False, default=0)
    total_cents          = db.Column(db.Integer, nullable=False, default=0)

    delivery_address     = db.Column(db.String(255), nullable=False)
    delivery_city        = db.Column(db.String(100), nullable=False)
    delivery_notes       = db.Column(db.Text, nullable=True)

    estimated_delivery_at = db.Column(db.DateTime, nullable=True)
    delivered_at          = db.Column(db.DateTime, nullable=True)

    is_paid               = db.Column(db.Boolean, nullable=False, default=False)
    payment_method        = db.Column(db.String(50), nullable=True)

    created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))

    user       = db.relationship("User", back_populates="orders")
    restaurant = db.relationship("Restaurant", back_populates="orders")
    items      = db.relationship(
        "OrderItem",
        back_populates="order",
        lazy="select",
        cascade="all, delete-orphan"
    )
    payment    = db.relationship(
        "Payment",
        back_populates="order",
        uselist=False   
    )

    @property
    def subtotal(self) -> float:
        return self.subtotal_cents / 100

    @property
    def delivery_fee(self) -> float:
        return self.delivery_fee_cents / 100

    @property
    def total(self) -> float:
        return self.total_cents / 100

    def can_cancel(self) -> bool:
        """Customer can only cancel before restaurant starts preparing."""
        return self.status in [OrderStatus.PENDING, OrderStatus.CONFIRMED]

    def __repr__(self):
        return f"<Order id={self.id} number={self.order_number} status={self.status}>"

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "order_number": self.order_number,
            "status": self.status,
            "subtotal": self.subtotal,
            "delivery_fee": self.delivery_fee,
            "total": self.total,
            "delivery_address": self.delivery_address,
            "delivery_city": self.delivery_city,
            "delivery_notes": self.delivery_notes,
            "is_paid": self.is_paid,
            "payment_method": self.payment_method,
            "estimated_delivery_at": self.estimated_delivery_at.isoformat() if self.estimated_delivery_at else None,
            "delivered_at": self.delivered_at.isoformat() if self.delivered_at else None,
            "created_at": self.created_at.isoformat(),
            "items": [item.to_dict() for item in self.items],
        }


class OrderItem(db.Model):
    """
    One line item within an Order.
    Snapshots the menu item name and price at time of order
    so menu changes do not alter historical orders.
    """
    __tablename__ = "order_items"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)

    order_id = db.Column(
        db.Integer,
        db.ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    menu_item_id = db.Column(
        db.Integer,
        db.ForeignKey("menu_items.id", ondelete="SET NULL"),
        nullable=True 
    )

    item_name       = db.Column(db.String(100), nullable=False)
    item_price_cents = db.Column(db.Integer, nullable=False)
    quantity        = db.Column(db.Integer, nullable=False, default=1)
    special_instructions = db.Column(db.Text, nullable=True)

    order     = db.relationship("Order", back_populates="items")
    menu_item = db.relationship("MenuItem")

    @property
    def item_price(self) -> float:
        return self.item_price_cents / 100

    @property
    def line_total(self) -> float:
        """Total for this line: price × quantity."""
        return (self.item_price_cents * self.quantity) / 100

    def __repr__(self):
        return f"<OrderItem id={self.id} item={self.item_name} qty={self.quantity}>"

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "menu_item_id": self.menu_item_id,
            "item_name": self.item_name,
            "item_price": self.item_price,
            "quantity": self.quantity,
            "line_total": self.line_total,
            "special_instructions": self.special_instructions,
        }
