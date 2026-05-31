"""
models/payment.py — Payment Database Model
-------------------------------------------
Records every payment transaction linked to an order.
Stores Stripe payment intent IDs — never raw card data (PCI-DSS).
All amounts in cents.
"""

from datetime import datetime, timezone
from app.extensions import db


class PaymentStatus:
    PENDING   = "pending"    
    SUCCEEDED = "succeeded"  
    FAILED    = "failed"     
    REFUNDED  = "refunded"   
    PARTIAL_REFUND = "partial_refund"  

    ALL = [PENDING, SUCCEEDED, FAILED, REFUNDED, PARTIAL_REFUND]


class Payment(db.Model):
    __tablename__ = "payments"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)

    order_id = db.Column(
        db.Integer,
        db.ForeignKey("orders.id", ondelete="SET NULL"),
        nullable=True,
        unique=True,   
        index=True
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    stripe_payment_intent_id = db.Column(db.String(255), nullable=True, unique=True, index=True)

    stripe_client_secret = db.Column(db.String(500), nullable=True)

    stripe_charge_id = db.Column(db.String(255), nullable=True)

    amount_cents   = db.Column(db.Integer, nullable=False)
    currency       = db.Column(db.String(3), nullable=False, default="KES")

    refunded_cents = db.Column(db.Integer, nullable=False, default=0)

    status = db.Column(
        db.String(20),
        nullable=False,
        default=PaymentStatus.PENDING,
        index=True
    )

    payment_method = db.Column(db.String(50), nullable=True)  

    card_last4  = db.Column(db.String(4), nullable=True)
    card_brand  = db.Column(db.String(20), nullable=True) 

    webhook_event_type = db.Column(db.String(100), nullable=True)

    created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))
    paid_at    = db.Column(db.DateTime, nullable=True) 

    order = db.relationship("Order", back_populates="payment")
    user  = db.relationship("User")

    @property
    def amount(self) -> float:
        return self.amount_cents / 100

    @property
    def refunded(self) -> float:
        return self.refunded_cents / 100

    @property
    def net_amount(self) -> float:
        """Amount after refunds."""
        return (self.amount_cents - self.refunded_cents) / 100

    def __repr__(self):
        return f"<Payment id={self.id} amount=KES{self.amount} status={self.status}>"

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "order_id": self.order_id,
            "amount": self.amount,
            "currency": self.currency,
            "refunded": self.refunded,
            "net_amount": self.net_amount,
            "status": self.status,
            "payment_method": self.payment_method,
            "card_last4": self.card_last4,
            "card_brand": self.card_brand,
            "paid_at": self.paid_at.isoformat() if self.paid_at else None,
            "created_at": self.created_at.isoformat(),
        }
