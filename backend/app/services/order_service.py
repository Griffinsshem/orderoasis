"""
Order service — place orders, transition state, calculate totals.
Price snapshots are locked at order creation time.
"""
import logging
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional

from sqlalchemy.exc import IntegrityError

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


MAX_QUANTITY_PER_ITEM = 50


def _merge_duplicate_lines(items_data: list[dict]) -> list[dict]:
    """Combine repeated lines for the same dish into one line with the summed quantity."""
    merged: dict[str, dict] = {}
    for line in items_data:
        key = str(line["menu_item_id"])
        qty = int(line["quantity"])
        note = (line.get("special_instructions") or "").strip()
        if key not in merged:
            merged[key] = {"menu_item_id": key, "quantity": 0, "notes": []}
        merged[key]["quantity"] += qty
        if note and note not in merged[key]["notes"]:
            merged[key]["notes"].append(note)
    result = []
    for entry in merged.values():
        if entry["quantity"] > MAX_QUANTITY_PER_ITEM:
            raise OrderError(f"You can order at most {MAX_QUANTITY_PER_ITEM} of one item.", 400)
        result.append({
            "menu_item_id": entry["menu_item_id"],
            "quantity": entry["quantity"],
            "special_instructions": "; ".join(entry["notes"])[:500],
        })
    return result


def find_order_by_key(customer_id: str, idempotency_key: str) -> Optional[Order]:
    return Order.query.filter_by(
        customer_id=customer_id, idempotency_key=idempotency_key
    ).first()


def place_order(
    customer_id: str,
    restaurant_id: str,
    items_data: list[dict],
    delivery_address: dict,
    special_instructions: str = "",
    idempotency_key: Optional[str] = None,
) -> tuple[Order, bool]:
    """
    Create an order with price-locked OrderItems.
    Validates restaurant is open and all items belong to that restaurant.

    Returns (order, created). With an idempotency_key, sending the same key again
    returns the original order with created=False instead of making a second one.
    """
    if idempotency_key:
        existing = find_order_by_key(customer_id, idempotency_key)
        if existing:
            return existing, False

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

    items_data = _merge_duplicate_lines(items_data)

    # One query for every dish instead of one per line
    wanted_ids = [line["menu_item_id"] for line in items_data]
    found = {
        str(m.id): m
        for m in MenuItem.query.filter(
            MenuItem.id.in_(wanted_ids),
            MenuItem.restaurant_id == restaurant_id,
            MenuItem.deleted_at.is_(None),
            MenuItem.is_available.is_(True),
        ).all()
    }

    for item_data in items_data:
        menu_item = found.get(str(item_data["menu_item_id"]))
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
        idempotency_key=idempotency_key or None,
    )
    order.items = order_items

    db.session.add(order)
    try:
        db.session.commit()
    except IntegrityError:
        # Another request with the same key won the race: hand back its order.
        db.session.rollback()
        existing = find_order_by_key(customer_id, idempotency_key) if idempotency_key else None
        if existing:
            return existing, False
        raise

    # Send confirmation email (best-effort)
    customer = User.query.get(customer_id)
    if customer:
        try:
            send_order_confirmation_email(
                customer.email, customer.first_name, str(order.id)
            )
        except Exception:
            logger.warning("Order confirmation email failed for order %s", order.id)

    return order, True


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
    try:
        uuid.UUID(str(order_id))
    except ValueError:
        raise OrderError("Order not found.", 404)

    # Lock the row: a second request for the same order waits here, then sees the new status
    order = Order.query.filter_by(id=order_id).with_for_update().first()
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

    now = datetime.now(timezone.utc)
    order.status = OrderStatus(new_status)
    if new_status == "confirmed":
        order.confirmed_at = now
    elif new_status == "delivered":
        order.delivered_at = now
    elif new_status == "cancelled":
        order.cancelled_at = now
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
