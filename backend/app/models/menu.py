"""
models/menu.py — MenuItem Database Model
-----------------------------------------
Each MenuItem belongs to one Restaurant.
Prices stored in cents to avoid floating point rounding bugs.
"""

from datetime import datetime, timezone
from app.extensions import db


class MenuCategory:
    APPETIZER   = "appetizer"
    MAIN_COURSE = "main_course"
    DESSERT     = "dessert"
    BEVERAGE    = "beverage"
    SIDE        = "side"
    SPECIAL     = "special"
    ALL = [APPETIZER, MAIN_COURSE, DESSERT, BEVERAGE, SIDE, SPECIAL]


class MenuItem(db.Model):
    __tablename__ = "menu_items"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)

    restaurant_id = db.Column(
        db.Integer,
        db.ForeignKey("restaurants.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    name        = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=True)
    category    = db.Column(db.String(50), nullable=False, default=MenuCategory.MAIN_COURSE)

    price_cents = db.Column(db.Integer, nullable=False)

    image_url = db.Column(db.String(500), nullable=True)

    is_available    = db.Column(db.Boolean, nullable=False, default=True)
    is_vegetarian   = db.Column(db.Boolean, nullable=False, default=False)
    is_vegan        = db.Column(db.Boolean, nullable=False, default=False)
    is_gluten_free  = db.Column(db.Boolean, nullable=False, default=False)

    preparation_time_minutes = db.Column(db.Integer, nullable=False, default=15)

    created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))

    restaurant = db.relationship("Restaurant", back_populates="menu_items")

    @property
    def price(self) -> float:
        """Price in KES."""
        return self.price_cents / 100

    def __repr__(self):
        return f"<MenuItem id={self.id} name={self.name} price=KES{self.price}>"

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "restaurant_id": self.restaurant_id,
            "name": self.name,
            "description": self.description,
            "category": self.category,
            "price": self.price,
            "image_url": self.image_url,
            "is_available": self.is_available,
            "is_vegetarian": self.is_vegetarian,
            "is_vegan": self.is_vegan,
            "is_gluten_free": self.is_gluten_free,
            "preparation_time_minutes": self.preparation_time_minutes,
        }
