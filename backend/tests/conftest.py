"""Pytest configuration and shared fixtures for OrderOasis backend tests."""
import pytest
import uuid
from datetime import datetime, timezone

from app import create_app
from app.extensions import db as _db
from app.models.user import User
from app.models.restaurant import Restaurant
from app.models.menu_item import MenuItem
from app.models.order import Order, OrderItem


# ---------------------------------------------------------------------------
# App / DB fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(scope="session")
def app():
    """Create application with in-memory SQLite for the test session."""
    test_config = {
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "SQLALCHEMY_TRACK_MODIFICATIONS": False,
        "JWT_SECRET_KEY": "test-secret-key-not-for-production",
        "JWT_TOKEN_LOCATION": ["headers"],   # simpler than cookies in tests
        "BCRYPT_LOG_ROUNDS": 4,              # faster hashing in tests
        "RATELIMIT_ENABLED": False,
        "WTF_CSRF_ENABLED": False,
    }
    application = create_app(test_config)
    with application.app_context():
        _db.create_all()
        yield application
        _db.drop_all()


@pytest.fixture(scope="function")
def db(app):
    """Provide a clean database transaction that is rolled back after each test."""
    with app.app_context():
        connection = _db.engine.connect()
        transaction = connection.begin()
        # Bind the session to our controlled connection
        _db.session.bind = connection
        yield _db
        _db.session.remove()
        transaction.rollback()
        connection.close()


@pytest.fixture(scope="function")
def client(app):
    """Flask test client."""
    return app.test_client()


# ---------------------------------------------------------------------------
# Factory helpers
# ---------------------------------------------------------------------------

def _uid():
    return str(uuid.uuid4())


def make_user(db, *, email=None, password="Password123!", role="customer", **kwargs):
    email = email or f"user_{_uid()[:8]}@test.com"
    u = User(
        id=_uid(),
        email=email,
        role=role,
        is_active=True,
        created_at=datetime.now(timezone.utc),
        **kwargs,
    )
    u.set_password(password)
    db.session.add(u)
    db.session.commit()
    return u


def make_restaurant(db, owner, *, name=None, **kwargs):
    name = name or f"Restaurant {_uid()[:6]}"
    r = Restaurant(
        id=_uid(),
        owner_id=owner.id,
        name=name,
        slug=name.lower().replace(" ", "-"),
        cuisine_type="Test Cuisine",
        address="123 Test St",
        city="Nairobi",
        delivery_fee=150,
        min_order=500,
        avg_delivery_minutes=30,
        is_active=True,
        is_verified=True,
        created_at=datetime.now(timezone.utc),
        **kwargs,
    )
    db.session.add(r)
    db.session.commit()
    return r


def make_menu_item(db, restaurant, *, name=None, price=500, **kwargs):
    name = name or f"Item {_uid()[:6]}"
    m = MenuItem(
        id=_uid(),
        restaurant_id=restaurant.id,
        name=name,
        price=price,
        category="Mains",
        is_available=True,
        created_at=datetime.now(timezone.utc),
        **kwargs,
    )
    db.session.add(m)
    db.session.commit()
    return m


def make_order(db, customer, restaurant, items, *, status="pending", **kwargs):
    total = sum(i["quantity"] * i["unit_price"] for i in items)
    o = Order(
        id=_uid(),
        customer_id=customer.id,
        restaurant_id=restaurant.id,
        status=status,
        total_amount=total,
        delivery_address={
            "street": "1 Test Rd",
            "city": "Nairobi",
            "country": "Kenya",
            "latitude": None,
            "longitude": None,
            "instructions": None,
        },
        created_at=datetime.now(timezone.utc),
        **kwargs,
    )
    db.session.add(o)
    db.session.flush()
    for i in items:
        oi = OrderItem(
            id=_uid(),
            order_id=o.id,
            menu_item_id=i["menu_item_id"],
            quantity=i["quantity"],
            unit_price=i["unit_price"],
            subtotal=i["quantity"] * i["unit_price"],
            name_snapshot=i.get("name_snapshot", "Test Item"),
            price_snapshot=i["unit_price"],
        )
        db.session.add(oi)
    db.session.commit()
    return o


# ---------------------------------------------------------------------------
# Pre-built fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def customer(db):
    return make_user(db, email="customer@test.com", role="customer")


@pytest.fixture
def owner(db):
    return make_user(db, email="owner@test.com", role="restaurant_owner")


@pytest.fixture
def admin(db):
    return make_user(db, email="admin@test.com", role="admin")


@pytest.fixture
def restaurant(db, owner):
    return make_restaurant(db, owner, name="Test Bistro")


@pytest.fixture
def menu_item(db, restaurant):
    return make_menu_item(db, restaurant, name="Chicken Burger", price=750)


@pytest.fixture
def pending_order(db, customer, restaurant, menu_item):
    return make_order(db, customer, restaurant, [
        {
            "menu_item_id": menu_item.id,
            "quantity": 2,
            "unit_price": menu_item.price,
            "name_snapshot": menu_item.name,
        }
    ])


# ---------------------------------------------------------------------------
# Auth helpers
# ---------------------------------------------------------------------------

def login(client, email, password="Password123!"):
    """Return the JWT access token for a user."""
    resp = client.post("/api/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, f"Login failed: {resp.get_json()}"
    return resp.get_json()["access_token"]


def auth_headers(token):
    return {"Authorization": f"Bearer {token}"}
