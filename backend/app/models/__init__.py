"""Import all models so Alembic autogenerates migrations correctly."""
from .user import User, UserRole  # noqa: F401
from .restaurant import Restaurant  # noqa: F401
from .menu import MenuItem  # noqa: F401
from .order import Order, OrderItem, OrderStatus  # noqa: F401
from .payment import Payment, PaymentStatus  # noqa: F401
from .review import Review  # noqa: F401
