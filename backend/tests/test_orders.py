"""Placing orders, order visibility and the status state machine."""
from app.extensions import db
from app.models.order import Order
from tests.conftest import place_order_payload


class TestPlaceOrder:
    def test_requires_login(self, api, restaurant, menu_item):
        resp = api.post("/api/v1/orders/", place_order_payload(restaurant, [(menu_item, 1)]))
        assert resp.status_code == 401

    def test_totals_use_restaurant_fee_and_16_percent_vat(self, api, customer, restaurant, menu_item):
        api.login(customer.email)
        resp = api.post("/api/v1/orders/", place_order_payload(restaurant, [(menu_item, 2)]))
        assert resp.status_code == 201, resp.get_json()
        body = resp.get_json()
        # subtotal 1000, delivery 50, VAT 16% of (1000 + 50) = 168
        assert body["subtotal"] == 1000.0
        assert body["delivery_fee"] == 50.0
        assert body["tax_amount"] == 168.0
        assert body["total_amount"] == 1218.0
        assert body["status"] == "pending"
        assert body["items"][0]["name_snapshot"] == "Nyama Choma"

    def test_price_is_snapshotted(self, api, customer, restaurant, menu_item):
        api.login(customer.email)
        order_id = api.post(
            "/api/v1/orders/", place_order_payload(restaurant, [(menu_item, 1), (menu_item, 1)])
        ).get_json()["id"]
        menu_item.price = 9999
        db.session.commit()
        body = api.get(f"/api/v1/orders/{order_id}").get_json()
        assert body["items"][0]["price_snapshot"] == 500.0

    def test_below_minimum_is_rejected(self, api, customer, restaurant, make_item):
        cheap = make_item(restaurant, "Soda", 50)
        api.login(customer.email)
        resp = api.post("/api/v1/orders/", place_order_payload(restaurant, [(cheap, 1)]))
        assert resp.status_code == 400
        assert "Minimum" in resp.get_json()["error"]

    def test_closed_restaurant_is_rejected(self, api, customer, restaurant, menu_item):
        restaurant.is_open = False
        db.session.commit()
        api.login(customer.email)
        resp = api.post("/api/v1/orders/", place_order_payload(restaurant, [(menu_item, 1)]))
        assert resp.status_code == 400

    def test_item_from_another_restaurant_is_rejected(
        self, api, customer, restaurant, other_owner, make_restaurant, make_item
    ):
        elsewhere = make_item(make_restaurant(other_owner, "Elsewhere"), "Foreign", 900)
        api.login(customer.email)
        resp = api.post("/api/v1/orders/", place_order_payload(restaurant, [(elsewhere, 1)]))
        assert resp.status_code == 400
        assert Order.query.count() == 0

    def test_unavailable_item_is_rejected(self, api, customer, restaurant, make_item):
        gone = make_item(restaurant, "Gone", 900, is_available=False)
        api.login(customer.email)
        assert api.post("/api/v1/orders/", place_order_payload(restaurant, [(gone, 1)])).status_code == 400

    def test_invalid_quantity_is_rejected(self, api, customer, restaurant, menu_item):
        api.login(customer.email)
        for qty in (0, -1, 51):
            resp = api.post("/api/v1/orders/", place_order_payload(restaurant, [(menu_item, qty)]))
            assert resp.status_code == 422, qty

    def test_empty_order_is_rejected(self, api, customer, restaurant):
        api.login(customer.email)
        assert api.post("/api/v1/orders/", place_order_payload(restaurant, [])).status_code == 422


class TestOrderVisibility:
    def test_customer_lists_only_own_orders(self, api, customer, other_customer, restaurant, order):
        api.login(other_customer.email)
        assert api.get("/api/v1/orders/").get_json()["total"] == 0
        api2 = api
        api2.login(customer.email)
        assert api2.get("/api/v1/orders/").get_json()["total"] == 1

    def test_customer_cannot_read_someone_elses_order(self, api, other_customer, order):
        api.login(other_customer.email)
        assert api.get(f"/api/v1/orders/{order.id}").status_code == 403

    def test_owner_of_the_restaurant_can_read_the_order(self, api, owner, order):
        api.login(owner.email)
        assert api.get(f"/api/v1/orders/{order.id}").status_code == 200

    def test_unrelated_owner_cannot_read_the_order(self, api, other_owner, order):
        api.login(other_owner.email)
        assert api.get(f"/api/v1/orders/{order.id}").status_code == 403


class TestStatusTransitions:
    def _set(self, api, order, status):
        return api.patch(f"/api/v1/orders/{order.id}/status", {"status": status})

    def test_owner_advances_through_the_whole_flow(self, api, owner, order):
        api.login(owner.email)
        for status in ("confirmed", "preparing", "out_for_delivery", "delivered"):
            resp = self._set(api, order, status)
            assert resp.status_code == 200, (status, resp.get_json())
            assert resp.get_json()["status"] == status

    def test_cannot_skip_steps(self, api, owner, order):
        api.login(owner.email)
        assert self._set(api, order, "delivered").status_code == 400

    def test_unknown_status_is_rejected(self, api, owner, order):
        api.login(owner.email)
        assert self._set(api, order, "teleported").status_code == 422

    def test_other_owner_cannot_touch_the_order(self, api, other_owner, order):
        api.login(other_owner.email)
        assert self._set(api, order, "confirmed").status_code == 404

    def test_customer_can_cancel_a_pending_order(self, api, customer, order):
        api.login(customer.email)
        resp = self._set(api, order, "cancelled")
        assert resp.status_code == 200 and resp.get_json()["status"] == "cancelled"

    def test_customer_cannot_confirm_their_own_order(self, api, customer, order):
        api.login(customer.email)
        assert self._set(api, order, "confirmed").status_code == 403

    def test_other_customer_cannot_cancel_it(self, api, other_customer, order):
        api.login(other_customer.email)
        assert self._set(api, order, "cancelled").status_code == 404

    def test_customer_cannot_cancel_after_preparation_starts(self, api, customer, owner, order):
        owner_api = api
        owner_api.login(owner.email)
        self._set(owner_api, order, "confirmed")
        self._set(owner_api, order, "preparing")
        owner_api.post("/api/v1/auth/logout")
        owner_api.login(customer.email)
        assert self._set(owner_api, order, "cancelled").status_code == 400

    def test_admin_can_transition(self, api, admin, order):
        api.login(admin.email)
        assert self._set(api, order, "confirmed").status_code == 200
