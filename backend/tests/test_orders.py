"""
test_orders.py — Order Endpoint Tests
"""

import json


class TestOrdersProtected:
    """Order endpoints require authentication."""

    def test_place_order_requires_auth(self, client):
        """Unauthenticated request to place order returns 401."""
        response = client.post(
            "/api/orders/",
            data=json.dumps({
                "restaurant_id": 1,
                "items": [{"menu_item_id": 1, "quantity": 1}],
                "delivery_address": "123 Test St",
                "delivery_city": "Nairobi"
            }),
            content_type="application/json"
        )
        assert response.status_code == 401

    def test_my_orders_requires_auth(self, client):
        """Unauthenticated request to my orders returns 401."""
        response = client.get("/api/orders/my")
        assert response.status_code == 401

    def test_admin_users_requires_auth(self, client):
        """Admin users list requires auth."""
        response = client.get("/api/users/")
        assert response.status_code == 401
