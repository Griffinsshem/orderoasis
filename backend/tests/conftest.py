"""Shared pytest fixtures for the OrderOasis backend.

Tests run against a real PostgreSQL database (the models use JSONB, native
UUID and enum types, so SQLite cannot stand in for it). Point TEST_DATABASE_URL
at an empty database; every test starts with all tables truncated.
"""
import os
import uuid

import bcrypt
import pytest

os.environ["FLASK_ENV"] = "testing"  # keeps Redis out of the tests
# Token signing reads these from the environment. CI has no .env file.
os.environ.setdefault("SECRET_KEY", "test-secret-key-not-for-production")
os.environ.setdefault("JWT_SECRET_KEY", "test-jwt-secret-key-not-for-production-use")

from app import create_app
from app.extensions import db as _db
from app.models.menu import MenuItem
from app.models.order import Order, OrderItem, OrderStatus
from app.models.restaurant import Restaurant
from app.models.user import User, UserRole

PASSWORD = "Str0ng!Passw0rd"
# Hash once at import time. Bcrypt at production cost makes the suite crawl.
_PASSWORD_HASH = bcrypt.hashpw(PASSWORD.encode(), bcrypt.gensalt(rounds=4)).decode()

BASE_URL = "https://localhost"  # auth cookies are Secure, so tests speak HTTPS


@pytest.fixture(scope="session")
def app():
    application = create_app("testing")
    with application.app_context():
        _db.drop_all()
        _db.create_all()
        yield application
        _db.session.remove()
        _db.drop_all()


@pytest.fixture(autouse=True)
def _clean_db(app):
    """Empty every table before each test."""
    _db.session.remove()
    tables = ", ".join(f'"{t.name}"' for t in reversed(_db.metadata.sorted_tables))
    _db.session.execute(_db.text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))
    _db.session.commit()
    yield
    _db.session.remove()


class Api:
    """Thin wrapper around the Flask test client.

    Keeps the auth cookies between calls and echoes the CSRF cookie back in the
    X-CSRF-TOKEN header on state-changing requests, like the real frontend.
    """

    def __init__(self, client):
        self.client = client

    def _csrf_headers(self, method):
        if method == "GET":
            return {}
        cookie = self.client.get_cookie("csrf_access_token", domain="localhost")
        return {"X-CSRF-TOKEN": cookie.value} if cookie else {}

    def request(self, method, path, **kwargs):
        headers = {**self._csrf_headers(method), **kwargs.pop("headers", {})}
        return self.client.open(path, method=method, base_url=BASE_URL, headers=headers, **kwargs)

    def get(self, path, **kw):
        return self.request("GET", path, **kw)

    def post(self, path, json=None, **kw):
        return self.request("POST", path, json=json, **kw)

    def patch(self, path, json=None, **kw):
        return self.request("PATCH", path, json=json, **kw)

    def login(self, email, password=PASSWORD):
        resp = self.post("/api/v1/auth/login", {"email": email, "password": password})
        assert resp.status_code == 200, resp.get_json()
        return resp


@pytest.fixture
def api(app):
    return Api(app.test_client())


@pytest.fixture
def make_api(app):
    """Build extra independent clients (separate cookie jars) for multi-user tests."""
    return lambda: Api(app.test_client())


# ---------------------------------------------------------------------------
# Factories
# ---------------------------------------------------------------------------

def _make_user(email, role=UserRole.CUSTOMER, verified=True, **kw):
    user = User(
        email=email,
        first_name=kw.pop("first_name", "Test"),
        last_name=kw.pop("last_name", "User"),
        role=role,
        is_verified=verified,
        password_hash=_PASSWORD_HASH,
        **kw,
    )
    _db.session.add(user)
    _db.session.commit()
    return user


@pytest.fixture
def make_user(app):
    return _make_user


@pytest.fixture
def customer(app):
    return _make_user("customer@test.com")


@pytest.fixture
def other_customer(app):
    return _make_user("other@test.com")


@pytest.fixture
def owner(app):
    return _make_user("owner@test.com", UserRole.RESTAURANT_OWNER)


@pytest.fixture
def other_owner(app):
    return _make_user("owner2@test.com", UserRole.RESTAURANT_OWNER)


@pytest.fixture
def admin(app):
    return _make_user("admin@test.com", UserRole.ADMIN)


def _make_restaurant(owner, name="Test Bistro", **kw):
    defaults = dict(
        slug=name.lower().replace(" ", "-"),
        cuisine_type="Kenyan",
        description="A test restaurant",
        address="1 Test Street",
        city="Nairobi",
        is_open=True,
        is_active=True,
        min_order_amount=200,
        delivery_fee=50,
        estimated_delivery_minutes=30,
    )
    defaults.update(kw)
    restaurant = Restaurant(owner_id=owner.id, name=name, **defaults)
    _db.session.add(restaurant)
    _db.session.commit()
    return restaurant


@pytest.fixture
def make_restaurant(app):
    return _make_restaurant


@pytest.fixture
def restaurant(owner):
    return _make_restaurant(owner)


def _make_item(restaurant, name="Nyama Choma", price=500, **kw):
    item = MenuItem(
        restaurant_id=restaurant.id, name=name, price=price, category=kw.pop("category", "Mains"), **kw
    )
    _db.session.add(item)
    _db.session.commit()
    return item


@pytest.fixture
def make_item(app):
    return _make_item


@pytest.fixture
def menu_item(restaurant):
    return _make_item(restaurant)


@pytest.fixture
def order(customer, restaurant, menu_item):
    """A pending order for 2 x menu_item (subtotal 1000)."""
    o = Order(
        customer_id=customer.id,
        restaurant_id=restaurant.id,
        status=OrderStatus.PENDING,
        subtotal=1000,
        delivery_fee=50,
        tax=168,
        total=1218,
        delivery_address_snapshot={"street": "1 Test Rd", "city": "Nairobi"},
    )
    o.items = [
        OrderItem(
            menu_item_id=menu_item.id,
            name_snapshot=menu_item.name,
            price_snapshot=500,
            quantity=2,
            line_total=1000,
        )
    ]
    _db.session.add(o)
    _db.session.commit()
    return o


def place_order_payload(restaurant, items, **kw):
    """Request body for POST /orders. items = [(menu_item, quantity), ...]"""
    return {
        "restaurant_id": str(restaurant.id),
        "items": [{"menu_item_id": str(m.id), "quantity": q} for m, q in items],
        "delivery_address": {"street": "1 Test Rd", "city": "Nairobi"},
        **kw,
    }


@pytest.fixture
def outbox(app, monkeypatch):
    """Route all email through a fake Resend transport and collect what was sent."""
    from app.services import email_service

    sent = []

    def fake_post(api_key, sender, subject, recipient, body):
        sent.append({"api_key": api_key, "from": sender, "subject": subject, "to": recipient, "body": body})

    monkeypatch.setitem(app.config, "RESEND_API_KEY", "re_test_key")
    monkeypatch.setitem(app.config, "FRONTEND_URL", "https://shop.example")
    monkeypatch.setattr(email_service, "_post_resend", fake_post)
    return sent
