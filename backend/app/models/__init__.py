"""
models/__init__.py — Import all models here
--------------------------------------------
SQLAlchemy needs all models imported before it can resolve
string-based relationships like "Order", "Restaurant".
This file is the single place that loads them all.
"""

from app.models.user import User, UserRole
from app.models.restaurant import Restaurant
from app.models.menu import MenuItem
from app.models.order import Order, OrderItem
from app.models.payment import Payment

__all__ = ["User", "UserRole", "Restaurant", "MenuItem", "Order", "OrderItem", "Payment"]
