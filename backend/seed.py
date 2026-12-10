"""
Seed the OrderOasis database with realistic dev data.
Run from the backend directory with the venv active:
    python seed.py
"""
import sys
import os

# Ensure the app can be imported
sys.path.insert(0, os.path.dirname(__file__))

from app import create_app
from app.extensions import db
from app.models.user import User, UserRole
from app.models.restaurant import Restaurant
from app.models.menu import MenuItem
from app.models.order import Order, OrderItem, OrderStatus
from app.models.review import Review
from datetime import datetime, timezone, timedelta
import uuid

def _refuse_remote_database():
    """seed() DROPS EVERY TABLE. Never let it run against a hosted database by accident."""
    from urllib.parse import urlparse
    url = os.environ.get("DATABASE_URL", "")
    host = (urlparse(url).hostname or "localhost").lower()
    local = host in ("localhost", "127.0.0.1", "::1", "")
    if not local and os.environ.get("ALLOW_REMOTE_SEED") != "1":
        sys.exit(
            f"Refusing to seed: DATABASE_URL points at a remote host ({host}).\n"
            "seed.py deletes ALL data. If you really mean it, re-run with ALLOW_REMOTE_SEED=1."
        )


_refuse_remote_database()
app = create_app()

HOURS = {
    "monday":    {"open": "08:00", "close": "22:00"},
    "tuesday":   {"open": "08:00", "close": "22:00"},
    "wednesday": {"open": "08:00", "close": "22:00"},
    "thursday":  {"open": "08:00", "close": "22:00"},
    "friday":    {"open": "08:00", "close": "23:00"},
    "saturday":  {"open": "09:00", "close": "23:00"},
    "sunday":    {"open": "10:00", "close": "21:00"},
}

def seed():
    with app.app_context():
        print("Dropping all tables and re-creating …")
        db.drop_all()
        db.create_all()

        # ── Users ──────────────────────────────────────────────────────────
        print("Creating users …")

        customer = User(
            email="customer@orderoasis.dev",
            first_name="Alex",
            last_name="Kamau",
            role=UserRole.CUSTOMER,
            is_active=True,
            is_verified=True,
        )
        customer.set_password("Dev@1234")

        owner = User(
            email="owner@orderoasis.dev",
            first_name="Fatima",
            last_name="Osei",
            role=UserRole.RESTAURANT_OWNER,
            is_active=True,
            is_verified=True,
        )
        owner.set_password("Dev@1234")

        owner2 = User(
            email="owner2@orderoasis.dev",
            first_name="David",
            last_name="Mwangi",
            role=UserRole.RESTAURANT_OWNER,
            is_active=True,
            is_verified=True,
        )
        owner2.set_password("Dev@1234")

        admin = User(
            email="admin@orderoasis.dev",
            first_name="Admin",
            last_name="User",
            role=UserRole.ADMIN,
            is_active=True,
            is_verified=True,
        )
        admin.set_password("Dev@1234")

        db.session.add_all([customer, owner, owner2, admin])
        db.session.flush()  # get UUIDs

        # ── Restaurants ────────────────────────────────────────────────────
        print("Creating restaurants …")

        resto1 = Restaurant(
            owner_id=owner.id,
            name="Mama's Kitchen",
            slug="mamas-kitchen",
            description="Authentic Kenyan home cooking — nyama choma, ugali, and more.",
            cuisine_type="Kenyan",
            address="Kenyatta Avenue, CBD",
            city="Nairobi",
            latitude=-1.2864,
            longitude=36.8172,
            is_open=True,
            min_order_amount=200.00,
            delivery_fee=50.00,
            estimated_delivery_minutes=35,
            rating=4.70,
            review_count=128,
            opening_hours=HOURS,
            image_url="https://images.unsplash.com/photo-1565299507177-b0ac66763828?w=800",
            banner_url="https://images.unsplash.com/photo-1565299507177-b0ac66763828?w=1600&q=80",
        )

        resto2 = Restaurant(
            owner_id=owner.id,
            name="Pizza Palace",
            slug="pizza-palace",
            description="New York–style pizza, calzones, and loaded garlic bread.",
            cuisine_type="Italian",
            address="Westlands Road",
            city="Nairobi",
            latitude=-1.2673,
            longitude=36.8116,
            is_open=True,
            min_order_amount=350.00,
            delivery_fee=70.00,
            estimated_delivery_minutes=40,
            rating=4.40,
            review_count=86,
            opening_hours=HOURS,
            image_url="https://images.unsplash.com/photo-1513104890138-7c749659a591?w=800",
            banner_url="https://images.unsplash.com/photo-1513104890138-7c749659a591?w=1600&q=80",
        )

        resto3 = Restaurant(
            owner_id=owner2.id,
            name="Burger Barn",
            slug="burger-barn",
            description="Smash burgers, hand-cut fries, and thick milkshakes.",
            cuisine_type="American",
            address="Ngong Road, Karen",
            city="Nairobi",
            latitude=-1.3176,
            longitude=36.7577,
            is_open=False,
            min_order_amount=300.00,
            delivery_fee=60.00,
            estimated_delivery_minutes=30,
            rating=4.20,
            review_count=54,
            opening_hours=HOURS,
            image_url="https://images.unsplash.com/photo-1568901346375-23c9450c58cd?w=800",
            banner_url="https://images.unsplash.com/photo-1568901346375-23c9450c58cd?w=1600&q=80",
        )

        db.session.add_all([resto1, resto2, resto3])
        db.session.flush()

        # ── Menu Items ─────────────────────────────────────────────────────
        print("Creating menu items …")

        # Mama's Kitchen
        mk_items = [
            MenuItem(restaurant_id=resto1.id, name="Nyama Choma (500g)", description="Slow-roasted goat ribs with kachumbari salad.", price=550.00, category="Mains", is_featured=True, preparation_time_minutes=45, spice_level=1),
            MenuItem(restaurant_id=resto1.id, name="Ugali & Sukuma Wiki", description="Stiff maize meal with sautéed collard greens.", price=180.00, category="Mains", is_vegetarian=True, is_vegan=True, preparation_time_minutes=15),
            MenuItem(restaurant_id=resto1.id, name="Chicken Stew", description="Tender chicken simmered in tomato and onion gravy.", price=320.00, category="Mains", is_featured=True, preparation_time_minutes=20, spice_level=2),
            MenuItem(restaurant_id=resto1.id, name="Mukimo", description="Mashed potato with peas, maize, and greens.", price=200.00, category="Mains", is_vegetarian=True, preparation_time_minutes=20),
            MenuItem(restaurant_id=resto1.id, name="Mandazi (4 pcs)", description="Lightly sweetened fried dough — perfect with chai.", price=80.00, category="Snacks", is_vegetarian=True, preparation_time_minutes=10),
            MenuItem(restaurant_id=resto1.id, name="Chai (500ml)", description="Kenyan spiced milk tea.", price=60.00, category="Drinks", is_vegetarian=True, is_vegan=False, preparation_time_minutes=5),
            MenuItem(restaurant_id=resto1.id, name="Soda (330ml)", description="Chilled Coca-Cola, Fanta, or Sprite.", price=50.00, category="Drinks", is_vegetarian=True, is_vegan=True, preparation_time_minutes=2),
        ]

        # Pizza Palace
        pp_items = [
            MenuItem(restaurant_id=resto2.id, name="Margherita Pizza (12\")", description="San Marzano tomato, fresh mozzarella, basil.", price=680.00, category="Pizzas", is_vegetarian=True, preparation_time_minutes=20),
            MenuItem(restaurant_id=resto2.id, name="Pepperoni Pizza (12\")", description="Loaded with spicy pepperoni and mozzarella.", price=780.00, category="Pizzas", is_featured=True, preparation_time_minutes=22, spice_level=2),
            MenuItem(restaurant_id=resto2.id, name="BBQ Chicken Pizza (12\")", description="Smoky BBQ sauce, grilled chicken, red onion.", price=820.00, category="Pizzas", is_featured=True, preparation_time_minutes=22),
            MenuItem(restaurant_id=resto2.id, name="Veggie Supreme (12\")", description="Bell peppers, mushrooms, olives, onions.", price=720.00, category="Pizzas", is_vegetarian=True, preparation_time_minutes=20),
            MenuItem(restaurant_id=resto2.id, name="Garlic Bread (6 pcs)", description="Toasted baguette with garlic butter and herbs.", price=250.00, category="Sides", is_vegetarian=True, preparation_time_minutes=10),
            MenuItem(restaurant_id=resto2.id, name="Caesar Salad", description="Romaine, croutons, parmesan, Caesar dressing.", price=320.00, category="Sides", is_vegetarian=True, preparation_time_minutes=8),
            MenuItem(restaurant_id=resto2.id, name="Tiramisu", description="Classic Italian dessert with espresso and mascarpone.", price=280.00, category="Desserts", is_vegetarian=True, preparation_time_minutes=5),
            MenuItem(restaurant_id=resto2.id, name="Soft Drink (330ml)", description="Chilled Coke, Sprite, or Fanta.", price=80.00, category="Drinks", is_vegetarian=True, is_vegan=True, preparation_time_minutes=2),
        ]

        # Burger Barn
        bb_items = [
            MenuItem(restaurant_id=resto3.id, name="Classic Smash Burger", description="Double smash patties, American cheese, pickles, special sauce.", price=580.00, category="Burgers", is_featured=True, preparation_time_minutes=12),
            MenuItem(restaurant_id=resto3.id, name="BBQ Bacon Burger", description="Smash patty, crispy bacon, cheddar, onion rings, BBQ.", price=680.00, category="Burgers", is_featured=True, preparation_time_minutes=14, spice_level=1),
            MenuItem(restaurant_id=resto3.id, name="Veggie Burger", description="Black bean patty, avocado, lettuce, tomato.", price=520.00, category="Burgers", is_vegetarian=True, preparation_time_minutes=12),
            MenuItem(restaurant_id=resto3.id, name="Hand-Cut Fries", description="Thick-cut fries tossed in sea salt.", price=200.00, category="Sides", is_vegetarian=True, is_vegan=True, preparation_time_minutes=10),
            MenuItem(restaurant_id=resto3.id, name="Loaded Fries", description="Fries topped with cheese sauce, jalapeños, sour cream.", price=300.00, category="Sides", is_vegetarian=True, preparation_time_minutes=12, spice_level=3),
            MenuItem(restaurant_id=resto3.id, name="Chocolate Milkshake", description="Thick shake made with real ice cream.", price=350.00, category="Drinks", is_vegetarian=True, preparation_time_minutes=5),
            MenuItem(restaurant_id=resto3.id, name="Soft Drink (330ml)", description="Chilled Coke, Sprite, or Fanta.", price=80.00, category="Drinks", is_vegetarian=True, is_vegan=True, preparation_time_minutes=2),
        ]

        all_items = mk_items + pp_items + bb_items
        db.session.add_all(all_items)
        db.session.flush()

        # ── Orders ─────────────────────────────────────────────────────────
        print("Creating orders …")

        delivery_addr = {
            "street": "14 Riverside Drive",
            "city": "Nairobi",
            "postcode": "00100",
            "lat": -1.2921,
            "lng": 36.8219,
        }

        # Delivered order (Mama's Kitchen)
        order1 = Order(
            customer_id=customer.id,
            restaurant_id=resto1.id,
            status=OrderStatus.DELIVERED,
            subtotal=730.00,
            delivery_fee=50.00,
            tax=62.40,
            total=842.40,
            delivery_address_snapshot=delivery_addr,
            is_paid=True,
            special_instructions="Please add extra kachumbari.",
            created_at=datetime.now(timezone.utc) - timedelta(days=3),
            confirmed_at=datetime.now(timezone.utc) - timedelta(days=3, minutes=-5),
            delivered_at=datetime.now(timezone.utc) - timedelta(days=3, minutes=-45),
        )
        db.session.add(order1)
        db.session.flush()

        db.session.add_all([
            OrderItem(
                order_id=order1.id,
                menu_item_id=mk_items[0].id,
                name_snapshot=mk_items[0].name,
                price_snapshot=mk_items[0].price,
                quantity=1,
                line_total=550.00,
            ),
            OrderItem(
                order_id=order1.id,
                menu_item_id=mk_items[1].id,
                name_snapshot=mk_items[1].name,
                price_snapshot=mk_items[1].price,
                quantity=1,
                line_total=180.00,
            ),
        ])

        # Pending order (Pizza Palace)
        order2 = Order(
            customer_id=customer.id,
            restaurant_id=resto2.id,
            status=OrderStatus.PENDING,
            subtotal=1060.00,
            delivery_fee=70.00,
            tax=90.80,
            total=1220.80,
            delivery_address_snapshot=delivery_addr,
            is_paid=False,
            created_at=datetime.now(timezone.utc) - timedelta(minutes=5),
        )
        db.session.add(order2)
        db.session.flush()

        db.session.add_all([
            OrderItem(
                order_id=order2.id,
                menu_item_id=pp_items[1].id,
                name_snapshot=pp_items[1].name,
                price_snapshot=pp_items[1].price,
                quantity=1,
                line_total=780.00,
            ),
            OrderItem(
                order_id=order2.id,
                menu_item_id=pp_items[4].id,
                name_snapshot=pp_items[4].name,
                price_snapshot=pp_items[4].price,
                quantity=1,
                line_total=250.00,
            ),
            OrderItem(
                order_id=order2.id,
                menu_item_id=pp_items[7].id,
                name_snapshot=pp_items[7].name,
                price_snapshot=pp_items[7].price,
                quantity=1,
                line_total=80.00,
            ),
        ])

        # Confirmed / preparing order (Mama's Kitchen)
        order3 = Order(
            customer_id=customer.id,
            restaurant_id=resto1.id,
            status=OrderStatus.PREPARING,
            subtotal=560.00,
            delivery_fee=50.00,
            tax=48.80,
            total=658.80,
            delivery_address_snapshot=delivery_addr,
            is_paid=True,
            created_at=datetime.now(timezone.utc) - timedelta(minutes=20),
            confirmed_at=datetime.now(timezone.utc) - timedelta(minutes=18),
        )
        db.session.add(order3)
        db.session.flush()

        db.session.add_all([
            OrderItem(
                order_id=order3.id,
                menu_item_id=mk_items[2].id,
                name_snapshot=mk_items[2].name,
                price_snapshot=mk_items[2].price,
                quantity=1,
                line_total=320.00,
            ),
            OrderItem(
                order_id=order3.id,
                menu_item_id=mk_items[3].id,
                name_snapshot=mk_items[3].name,
                price_snapshot=mk_items[3].price,
                quantity=1,
                line_total=200.00,
            ),
            OrderItem(
                order_id=order3.id,
                menu_item_id=mk_items[6].id,
                name_snapshot=mk_items[6].name,
                price_snapshot=mk_items[6].price,
                quantity=1,
                line_total=50.00,
            ),
        ])

        # ── Reviews ────────────────────────────────────────────────────────
        print("Creating reviews …")

        review1 = Review(
            user_id=customer.id,
            restaurant_id=resto1.id,
            order_id=order1.id,
            rating=5,
            comment="Absolutely delicious! The nyama choma was perfectly cooked and the kachumbari was fresh. Will order again.",
            created_at=datetime.now(timezone.utc) - timedelta(days=2),
        )
        db.session.add(review1)

        db.session.commit()

        print()
        print("✅  Seed complete!")
        print()
        print("  Credentials (password: Dev@1234)")
        print("  ─────────────────────────────────────────")
        print("  customer@orderoasis.dev   → Customer")
        print("  owner@orderoasis.dev      → Restaurant Owner (Mama's Kitchen + Pizza Palace)")
        print("  owner2@orderoasis.dev     → Restaurant Owner (Burger Barn)")
        print("  admin@orderoasis.dev      → Admin")
        print()
        print("  Restaurants: Mama's Kitchen (open), Pizza Palace (open), Burger Barn (closed)")
        print("  Orders:      1 delivered, 1 preparing, 1 pending")
        print("  Reviews:     1 (5-star on Mama's Kitchen)")


if __name__ == "__main__":
    seed()
