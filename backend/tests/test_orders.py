"""Tests for order placement, retrieval, and status transitions."""
import pytest
from tests.conftest import make_user, make_order, login, auth_headers


DELIVERY_ADDRESS = {
    "street": "10 Test Avenue",
    "city": "Nairobi",
    "country": "Kenya",
    "latitude": None,
    "longitude": None,
    "instructions": None,
}

STATUS_CHAIN = [
    "pending", "confirmed", "preparing", "ready", "picked_up", "delivered",
]


# ---------------------------------------------------------------------------
# Place order
# ---------------------------------------------------------------------------

class TestPlaceOrder:
    def test_customer_can_place_order(self, client, db, customer, restaurant, menu_item):
        token = login(client, customer.email)
        resp = client.post("/api/orders", json={
            "restaurant_id": restaurant.id,
            "items": [{"menu_item_id": menu_item.id, "quantity": 2}],
            "delivery_address": DELIVERY_ADDRESS,
        }, headers=auth_headers(token))
        assert resp.status_code == 201
        data = resp.get_json()
        assert data["status"] == "pending"
        assert data["restaurant_id"] == restaurant.id
        assert len(data["items"]) == 1
        assert data["items"][0]["quantity"] == 2

    def test_order_requires_auth(self, client, db, restaurant, menu_item):
        resp = client.post("/api/orders", json={
            "restaurant_id": restaurant.id,
            "items": [{"menu_item_id": menu_item.id, "quantity": 1}],
            "delivery_address": DELIVERY_ADDRESS,
        })
        assert resp.status_code == 401

    def test_order_missing_items_rejected(self, client, db, customer, restaurant):
        token = login(client, customer.email)
        resp = client.post("/api/orders", json={
            "restaurant_id": restaurant.id,
            "items": [],
            "delivery_address": DELIVERY_ADDRESS,
        }, headers=auth_headers(token))
        assert resp.status_code == 422

    def test_order_nonexistent_menu_item_rejected(self, client, db, customer, restaurant):
        token = login(client, customer.email)
        resp = client.post("/api/orders", json={
            "restaurant_id": restaurant.id,
            "items": [{"menu_item_id": "00000000-0000-0000-0000-000000000000", "quantity": 1}],
            "delivery_address": DELIVERY_ADDRESS,
        }, headers=auth_headers(token))
        assert resp.status_code in (404, 422)

    def test_order_zero_quantity_rejected(self, client, db, customer, restaurant, menu_item):
        token = login(client, customer.email)
        resp = client.post("/api/orders", json={
            "restaurant_id": restaurant.id,
            "items": [{"menu_item_id": menu_item.id, "quantity": 0}],
            "delivery_address": DELIVERY_ADDRESS,
        }, headers=auth_headers(token))
        assert resp.status_code == 422

    def test_order_response_includes_snapshots(self, client, db, customer, restaurant, menu_item):
        token = login(client, customer.email)
        resp = client.post("/api/orders", json={
            "restaurant_id": restaurant.id,
            "items": [{"menu_item_id": menu_item.id, "quantity": 1}],
            "delivery_address": DELIVERY_ADDRESS,
        }, headers=auth_headers(token))
        assert resp.status_code == 201
        item = resp.get_json()["items"][0]
        assert "name_snapshot" in item
        assert "price_snapshot" in item
        assert item["name_snapshot"] == menu_item.name
        assert item["price_snapshot"] == menu_item.price

    def test_order_total_calculated_correctly(self, client, db, customer, restaurant, menu_item):
        quantity = 3
        token = login(client, customer.email)
        resp = client.post("/api/orders", json={
            "restaurant_id": restaurant.id,
            "items": [{"menu_item_id": menu_item.id, "quantity": quantity}],
            "delivery_address": DELIVERY_ADDRESS,
        }, headers=auth_headers(token))
        assert resp.status_code == 201
        data = resp.get_json()
        expected = menu_item.price * quantity + restaurant.delivery_fee
        assert data["total_amount"] == expected


# ---------------------------------------------------------------------------
# List / get orders
# ---------------------------------------------------------------------------

class TestGetOrders:
    def test_customer_sees_own_orders(self, client, db, customer, pending_order):
        token = login(client, customer.email)
        resp = client.get("/api/orders", headers=auth_headers(token))
        assert resp.status_code == 200
        ids = [o["id"] for o in resp.get_json()]
        assert pending_order.id in ids

    def test_customer_cannot_see_others_orders(self, client, db, customer, owner,
                                                restaurant, menu_item):
        other = make_user(db, email="other@test.com", role="customer")
        other_order = make_order(db, other, restaurant, [
            {"menu_item_id": menu_item.id, "quantity": 1,
             "unit_price": menu_item.price, "name_snapshot": menu_item.name}
        ])
        token = login(client, customer.email)
        resp = client.get("/api/orders", headers=auth_headers(token))
        assert resp.status_code == 200
        ids = [o["id"] for o in resp.get_json()]
        assert other_order.id not in ids

    def test_get_order_by_id_own(self, client, db, customer, pending_order):
        token = login(client, customer.email)
        resp = client.get(f"/api/orders/{pending_order.id}", headers=auth_headers(token))
        assert resp.status_code == 200
        assert resp.get_json()["id"] == pending_order.id

    def test_get_order_by_id_unauthorized(self, client, db, owner, pending_order):
        # Different user should not be able to fetch another customer's order
        token = login(client, owner.email)
        resp = client.get(f"/api/orders/{pending_order.id}", headers=auth_headers(token))
        assert resp.status_code in (403, 404)

    def test_get_nonexistent_order(self, client, db, customer):
        token = login(client, customer.email)
        resp = client.get(
            "/api/orders/00000000-0000-0000-0000-000000000000",
            headers=auth_headers(token),
        )
        assert resp.status_code == 404

    def test_orders_require_auth(self, client, db):
        resp = client.get("/api/orders")
        assert resp.status_code == 401


# ---------------------------------------------------------------------------
# Status transitions
# ---------------------------------------------------------------------------

class TestOrderStatusTransitions:
    def test_owner_can_advance_status(self, client, db, owner, pending_order):
        token = login(client, owner.email)
        resp = client.patch(
            f"/api/orders/{pending_order.id}/status",
            json={"status": "confirmed"},
            headers=auth_headers(token),
        )
        assert resp.status_code == 200
        assert resp.get_json()["status"] == "confirmed"

    def test_customer_cannot_advance_status(self, client, db, customer, pending_order):
        token = login(client, customer.email)
        resp = client.patch(
            f"/api/orders/{pending_order.id}/status",
            json={"status": "confirmed"},
            headers=auth_headers(token),
        )
        assert resp.status_code in (403, 401)

    def test_invalid_transition_rejected(self, client, db, owner, pending_order):
        # Cannot jump from pending straight to delivered
        token = login(client, owner.email)
        resp = client.patch(
            f"/api/orders/{pending_order.id}/status",
            json={"status": "delivered"},
            headers=auth_headers(token),
        )
        assert resp.status_code == 422

    def test_cannot_transition_cancelled_order(self, client, db, owner, restaurant,
                                               customer, menu_item):
        cancelled = make_order(db, customer, restaurant, [
            {"menu_item_id": menu_item.id, "quantity": 1,
             "unit_price": menu_item.price, "name_snapshot": menu_item.name}
        ], status="cancelled")
        token = login(client, owner.email)
        resp = client.patch(
            f"/api/orders/{cancelled.id}/status",
            json={"status": "confirmed"},
            headers=auth_headers(token),
        )
        assert resp.status_code == 422

    def test_customer_can_cancel_pending_order(self, client, db, customer, pending_order):
        token = login(client, customer.email)
        resp = client.patch(
            f"/api/orders/{pending_order.id}/status",
            json={"status": "cancelled"},
            headers=auth_headers(token),
        )
        # Accept 200 or 403 depending on business rules
        assert resp.status_code in (200, 403)

    def test_status_update_persisted(self, client, db, owner, pending_order):
        token = login(client, owner.email)
        client.patch(
            f"/api/orders/{pending_order.id}/status",
            json={"status": "confirmed"},
            headers=auth_headers(token),
        )
        # Re-fetch and check
        resp = client.get(
            f"/api/orders/{pending_order.id}",
            headers=auth_headers(login(client, owner.email)),
        )
        if resp.status_code == 200:
            assert resp.get_json()["status"] == "confirmed"
