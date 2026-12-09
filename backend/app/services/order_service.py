"""
Order service — place orders, transition state, calculate totals.
Price snapshots are locked at order creation time.
"""
import logging
from decimal import Decimal
from typing import Optional

from app.extensions import db
from app.models.order import Order, OrderItem, OrderStatus, VALID_TRANSITIONS
from app.models.menu import MenuItem
from app.models.restaurant import Restaurant
from app.models.user import User
from .email_service import send_order_confirmation_email, send_order_status_email

logger = logging.getLogger(__name__)


class OrderError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.status_code = status_code


def _snapshot_delivery_address(address_data: dict) -> dict:
    """Return a frozen copy of the delivery address at checkout time."""
    return {
        "street": address_data.get("street", ""),
        "city": address_data.get("city", ""),
        "state": address_data.get("state", ""),
        "zip_code": address_data.get("zip_code", ""),
        "country": address_data.get("country", "KE"),
        "latitude": address_data.get("latitude"),
        "longitude": address_data.get("longitude"),
        "instructions": address_data.get("instructions", ""),
    }


def place_order(
    customer_id: str,
    restaurant_id: str,
    items_data: list[dict],
    delivery_address: dict,
    special_instructions: str = "",
) -> Order:
    """
    Create an order with price-locked OrderItems.
    Validates restaurant is open and all items belong to that restaurant.
    """
    restaurant = Restaurant.query.filter_by(
        id=restaurant_id, deleted_at=None
    ).first()
    if not restaurant:
        raise OrderError("Restaurant not found.", 404)

    if not restaurant.is_open:
        raise OrderError("Restaurant is currently closed.", 400)

    # Build order items with price snapshots
    order_items: list[OrderItem] = []
    subtotal = Decimal("0.00")

    for item_data in items_data:
        menu_item = MenuItem.query.filter_by(
            id=item_data["menu_item_id"],
            restaurant_id=restaurant_id,
            deleted_at=None,
            is_available=True,
        ).first()
        if not menu_item:
            raise OrderError(
                f"Menu item {item_data['menu_item_id']} not found or unavailable.", 400
            )

        quantity = int(item_data["quantity"])
        line_total = menu_item.price * quantity
        subtotal += line_total

        order_item = OrderItem(
            menu_item_id=menu_item.id,
            quantity=quantity,
            # Snapshots — locked forever
            name_snapshot=menu_item.name,
            price_snapshot=menu_item.price,
            line_total=line_total,
            special_instructions=item_data.get("special_instructions", ""),
        )
        order_items.append(order_item)

    # Validate minimum order
    min_order = restaurant.min_order_amount or Decimal("0.00")
    if subtotal < min_order:
        raise OrderError(
            f"Minimum order amount is {min_order}. "
            f"Your order total is {subtotal}.",
            400,
        )

    delivery_fee = restaurant.delivery_fee or Decimal("0.00")
    tax_rate = Decimal("0.16")  # 16% VAT (Kenya)
    tax = (subtotal + delivery_fee) * tax_rate
    total = subtotal + delivery_fee + tax

    order = Order(
        customer_id=customer_id,
        restaurant_id=restaurant_id,
        status=OrderStatus.PENDING,
        subtotal=subtotal,
        delivery_fee=delivery_fee,
        tax=tax.quantize(Decimal("0.01")),
        total=total.quantize(Decimal("0.01")),
        delivery_address_snapshot=_snapshot_delivery_address(delivery_address),
        special_instructions=special_instructions,
    )
    order.items = order_items

    db.session.add(order)
    db.session.commit()

    # Send confirmation email (best-effort)
    customer = User.query.get(customer_id)
    if customer:
        try:
            send_order_confirmation_email(
                customer.email, customer.first_name, str(order.id)
            )
        except Exception:
            logger.warning("Order confirmation email failed for order %s", order.id)

    return order


def transition_order_status(
    order_id: str,
    new_status: str,
    actor_id: str,
    actor_role: str,
) -> Order:
    """
    Move an order through its state machine.
    Enforces VALID_TRANSITIONS and role-based permissions.
    """
    order = Order.query.get(order_id)
    if not order:
        raise OrderError("Order not found.", 404)

    # Authorization: who may touch this order at all
    if actor_role == "admin":
        pass
    elif actor_role == "customer":
        if str(order.customer_id) != str(actor_id):
            raise OrderError("Order not found.", 404)
    elif actor_role == "restaurant_owner":
        if not order.restaurant or str(order.restaurant.owner_id) != str(actor_id):
            raise OrderError("Order not found.", 404)
    elif actor_role == "driver":
        if str(order.driver_id) != str(actor_id) or new_status != "delivered":
            raise OrderError("Forbidden.", 403)
    else:
        raise OrderError("Forbidden.", 403)

    current = order.status.value
    allowed = VALID_TRANSITIONS.get(current, [])

    if new_status not in allowed:
        raise OrderError(
            f"Cannot transition from '{current}' to '{new_status}'.", 400
        )

    # Role guards
    if actor_role == "customer":
        if new_status not in ("cancelled",):
            raise OrderError("Customers can only cancel orders.", 403)
        if current not in ("pending",):
            raise OrderError("Cannot cancel order at this stage.", 400)

    order.status = OrderStatus(new_status)
    db.session.commit()

    # Notify customer
    customer = User.query.get(str(order.customer_id))
    if customer:
        try:
            send_order_status_email(
                customer.email, customer.first_name, str(order.id), new_status
            )
        except Exception:
            logger.warning("Status email failed for order %s", order.id)

    return order
