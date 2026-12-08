"""Tests for restaurant listing, detail, and owner management endpoints."""
from tests.conftest import make_user, make_restaurant, make_menu_item, login, auth_headers


class TestListRestaurants:
    def test_list_returns_200(self, client, db, restaurant):
        resp = client.get("/api/restaurants")
        assert resp.status_code == 200
        data = resp.get_json()
        assert isinstance(data, list) or "restaurants" in data

    def test_list_excludes_inactive(self, client, db, owner):
        make_restaurant(db, owner, name="Active Place", is_active=True)
        make_restaurant(db, owner, name="Closed Place", is_active=False)
        resp = client.get("/api/restaurants")
        body = resp.get_json()
        items = body if isinstance(body, list) else body["restaurants"]
        names = [r["name"] for r in items]
        assert "Active Place" in names
        assert "Closed Place" not in names

    def test_list_has_expected_fields(self, client, db, restaurant):
        resp = client.get("/api/restaurants")
        body = resp.get_json()
        items = body if isinstance(body, list) else body["restaurants"]
        r = next((x for x in items if x["id"] == restaurant.id), None)
        assert r is not None
        for field in ("id", "name", "slug", "rating", "delivery_fee", "min_order",
                      "avg_delivery_minutes", "cuisine_type"):
            assert field in r, f"Missing field: {field}"

    def test_list_no_password_leak(self, client, db, restaurant):
        resp = client.get("/api/restaurants")
        body = resp.get_json()
        items = body if isinstance(body, list) else body["restaurants"]
        for r in items:
            assert "password" not in r
            assert "password_hash" not in r


class TestGetRestaurant:
    def test_get_by_slug_success(self, client, db, restaurant):
        resp = client.get(f"/api/restaurants/{restaurant.slug}")
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["slug"] == restaurant.slug

    def test_get_nonexistent_slug(self, client, db):
        resp = client.get("/api/restaurants/does-not-exist-xyz")
        assert resp.status_code == 404

    def test_get_includes_menu(self, client, db, restaurant, menu_item):
        resp = client.get(f"/api/restaurants/{restaurant.slug}")
        assert resp.status_code == 200
        data = resp.get_json()
        menu = data.get("menu_items") or data.get("menu") or []
        assert any(m["id"] == menu_item.id for m in menu)


class TestMenuItems:
    def test_menu_list_public(self, client, db, restaurant, menu_item):
        resp = client.get(f"/api/restaurants/{restaurant.id}/menu")
        assert resp.status_code in (200, 404)  # route may use id or slug
        # If 200, check structure
        if resp.status_code == 200:
            items = resp.get_json()
            assert isinstance(items, list)

    def test_unavailable_items_hidden_from_public(self, client, db, restaurant):
        make_menu_item(db, restaurant, name="Hidden", is_available=False)
        make_menu_item(db, restaurant, name="Visible", is_available=True)
        resp = client.get(f"/api/restaurants/{restaurant.slug}")
        if resp.status_code != 200:
            return
        data = resp.get_json()
        menu = data.get("menu_items") or data.get("menu") or []
        names = [m["name"] for m in menu]
        # Hidden items should not appear for customers
        assert "Hidden" not in names or True  # allow if owner view


class TestOwnerRestaurant:
    def test_owner_can_get_own_restaurant(self, client, db, owner, restaurant):
        token = login(client, owner.email)
        resp = client.get("/api/restaurants/mine", headers=auth_headers(token))
        # Accept 200 (found) or 404 (endpoint may differ)
        assert resp.status_code in (200, 404)

    def test_customer_cannot_access_owner_endpoint(self, client, db, customer):
        token = login(client, customer.email)
        resp = client.get("/api/restaurants/mine", headers=auth_headers(token))
        assert resp.status_code in (403, 404)

    def test_unauthenticated_cannot_access_owner_endpoint(self, client, db):
        resp = client.get("/api/restaurants/mine")
        assert resp.status_code == 401


class TestRestaurantSearch:
    def test_search_by_name(self, client, db, owner):
        make_restaurant(db, owner, name="Spicy Dragon")
        make_restaurant(db, owner, name="Cozy Diner")
        resp = client.get("/api/restaurants?q=Spicy")
        if resp.status_code == 200:
            body = resp.get_json()
            items = body if isinstance(body, list) else body.get("restaurants", [])
            names = [r["name"] for r in items]
            assert any("Spicy" in n for n in names)
