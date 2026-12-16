"""'Try the demo': server-side sign-in to shared demo accounts, with the accounts locked down."""
import pytest

from app.extensions import db
from app.models.order import Order
from app.models.user import UserRole
from tests.conftest import PASSWORD, place_order_payload

DEMO = "/api/v1/auth/demo-login"


@pytest.fixture
def demo_on(app, customer, owner, monkeypatch):
    monkeypatch.setitem(app.config, "DEMO_CUSTOMER_EMAIL", customer.email)
    monkeypatch.setitem(app.config, "DEMO_OWNER_EMAIL", owner.email)
    return customer, owner


class TestDemoLogin:
    def test_customer_slot_signs_in_with_cookies_and_no_password(self, api, demo_on):
        customer, _ = demo_on
        resp = api.post(DEMO, {"role": "customer"})
        assert resp.status_code == 200
        assert resp.get_json()["user"]["email"] == customer.email
        assert api.get("/api/v1/auth/me").status_code == 200
        assert "password" not in resp.get_data(as_text=True).lower()

    def test_owner_slot_signs_in_as_the_owner(self, api, demo_on):
        _, owner = demo_on
        body = api.post(DEMO, {"role": "owner"}).get_json()
        assert body["user"]["role"] == "restaurant_owner"
        assert body["user"]["email"] == owner.email

    def test_switched_off_by_default(self, api, customer):
        resp = api.post(DEMO, {"role": "customer"})
        assert resp.status_code == 404
        assert api.get("/api/v1/auth/me").status_code == 401

    def test_unknown_or_missing_role_is_refused(self, api, demo_on):
        for body in ({"role": "admin"}, {"role": "driver"}, {"role": ""}, {}, {"role": ["customer"]}):
            assert api.post(DEMO, body).status_code == 422, body
        assert api.post(DEMO, None).status_code == 422

    def test_form_style_cross_site_post_is_refused(self, api, demo_on):
        resp = api.post(DEMO, data={"role": "customer"})
        assert resp.status_code == 422
        assert api.get("/api/v1/auth/me").status_code == 401

    def test_cannot_reach_an_admin_even_if_misconfigured(self, app, api, admin, monkeypatch):
        monkeypatch.setitem(app.config, "DEMO_CUSTOMER_EMAIL", admin.email)
        assert admin.role == UserRole.ADMIN
        assert api.post(DEMO, {"role": "customer"}).status_code == 404
        assert api.get("/api/v1/auth/me").status_code == 401

    def test_wrong_role_for_the_slot_is_refused(self, app, api, customer, monkeypatch):
        monkeypatch.setitem(app.config, "DEMO_OWNER_EMAIL", customer.email)
        assert api.post(DEMO, {"role": "owner"}).status_code == 404

    def test_deleted_missing_or_2fa_accounts_are_refused(self, app, api, demo_on, monkeypatch):
        from datetime import datetime, timezone
        customer, owner = demo_on
        owner.totp_enabled = True
        customer.deleted_at = datetime.now(timezone.utc)
        db.session.commit()
        assert api.post(DEMO, {"role": "customer"}).status_code == 404
        assert api.post(DEMO, {"role": "owner"}).status_code == 404
        monkeypatch.setitem(app.config, "DEMO_CUSTOMER_EMAIL", "ghost@example.com")
        assert api.post(DEMO, {"role": "customer"}).status_code == 404

    def test_failure_messages_do_not_reveal_why(self, app, api, customer, admin, monkeypatch):
        off = api.post(DEMO, {"role": "customer"}).get_json()
        monkeypatch.setitem(app.config, "DEMO_CUSTOMER_EMAIL", admin.email)
        wrong = api.post(DEMO, {"role": "customer"}).get_json()
        assert off == wrong

    def test_is_rate_limited_per_minute_and_per_hour(self, app):
        """The limiter is off in tests, so check the limits registered on the route instead."""
        from app.extensions import limiter
        groups = limiter.limit_manager._decorated_limits["app.routes.auth.demo_login.demo_login"]
        found = {str(limit.limit) for group in groups for limit in group}
        assert any("3 per 1 minute" in f for f in found), found
        assert any("20 per 1 hour" in f for f in found), found


class TestDemoAccountsAreLockedDown:
    def test_cannot_change_password(self, api, demo_on):
        api.post(DEMO, {"role": "customer"})
        resp = api.post("/api/v1/auth/password/change", {
            "current_password": PASSWORD, "new_password": "Br4nd!NewPassw0rd", "new_password_confirm": "Br4nd!NewPassw0rd",
        })
        assert resp.status_code == 403
        assert resp.get_json()["code"] == "demo_account"

    def test_cannot_edit_profile(self, api, demo_on):
        customer, _ = demo_on
        api.post(DEMO, {"role": "customer"})
        assert api.patch("/api/v1/users/profile", {"first_name": "Hacked"}).status_code == 403
        db.session.expire_all()
        assert customer.first_name != "Hacked"

    def test_cannot_set_up_two_factor(self, api, demo_on):
        api.post(DEMO, {"role": "customer"})
        assert api.post("/api/v1/auth/2fa/setup").status_code == 403
        assert api.post("/api/v1/auth/2fa/enable", {"code": "123456"}).status_code == 403

    def test_password_reset_email_is_never_sent_for_demo_accounts(self, api, demo_on, outbox):
        customer, _ = demo_on
        resp = api.post("/api/v1/auth/password/reset-request", {"email": customer.email})
        assert resp.status_code == 200
        assert outbox == []

    def test_normal_users_can_still_change_their_profile(self, api, demo_on, other_customer):
        api.login(other_customer.email)
        assert api.patch("/api/v1/users/profile", {"first_name": "Ada"}).status_code == 200

    def test_demo_customer_can_still_order(self, api, demo_on, restaurant, menu_item):
        api.post(DEMO, {"role": "customer"})
        assert api.post("/api/v1/orders/", place_order_payload(restaurant, [(menu_item, 2)])).status_code == 201

    def test_demo_customer_has_a_daily_order_cap(self, api, demo_on, restaurant, menu_item, monkeypatch):
        import app.routes.orders as orders_routes
        monkeypatch.setattr(orders_routes, "DEMO_DAILY_ORDER_CAP", 2)
        api.post(DEMO, {"role": "customer"})
        payload = place_order_payload(restaurant, [(menu_item, 2)])
        assert api.post("/api/v1/orders/", payload).status_code == 201
        assert api.post("/api/v1/orders/", payload).status_code == 201
        resp = api.post("/api/v1/orders/", payload)
        assert resp.status_code == 429
        assert Order.query.count() == 2
