"""Public restaurant endpoints and the owner dashboard endpoints."""
from datetime import datetime, timezone

from app.extensions import db


class TestPublicList:
    def test_list_shape(self, api, restaurant):
        body = api.get("/api/v1/restaurants/").get_json()
        assert body["total"] == 1
        item = body["items"][0]
        for key in ("id", "name", "slug", "cuisine_type", "city", "logo_url", "cover_url",
                    "rating", "delivery_fee", "min_order", "avg_delivery_minutes", "is_open"):
            assert key in item, key
        assert item["delivery_fee"] == 50.0 and item["min_order"] == 200.0

    def test_works_without_trailing_slash(self, api, restaurant):
        assert api.get("/api/v1/restaurants").status_code == 200

    def test_hides_soft_deleted(self, api, restaurant):
        restaurant.deleted_at = datetime.now(timezone.utc)
        db.session.commit()
        assert api.get("/api/v1/restaurants/").get_json()["total"] == 0

    def test_search_and_cuisine_filter(self, api, owner, make_restaurant):
        make_restaurant(owner, "Mama Kitchen", cuisine_type="Kenyan")
        make_restaurant(owner, "Pizza Place", cuisine_type="Italian")
        by_name = api.get("/api/v1/restaurants/?search=pizza").get_json()
        assert [r["name"] for r in by_name["items"]] == ["Pizza Place"]
        by_cuisine = api.get("/api/v1/restaurants/?cuisine=kenyan").get_json()
        assert [r["name"] for r in by_cuisine["items"]] == ["Mama Kitchen"]

    def test_per_page_is_capped(self, api, restaurant):
        assert api.get("/api/v1/restaurants/?per_page=5000").get_json()["per_page"] <= 50


class TestDetail:
    def test_detail_includes_available_menu_only(self, api, restaurant, make_item):
        make_item(restaurant, "Ugali", 100)
        make_item(restaurant, "Sold Out", 100, is_available=False)
        body = api.get(f"/api/v1/restaurants/{restaurant.slug}").get_json()
        assert [m["name"] for m in body["menu_items"]] == ["Ugali"]
        assert isinstance(body["menu_items"][0]["price"], float)

    def test_unknown_slug_is_404(self, api):
        assert api.get("/api/v1/restaurants/nope").status_code == 404


class TestOwnerEndpoints:
    def test_mine_requires_owner_role(self, api, customer):
        assert api.get("/api/v1/restaurants/mine").status_code == 401
        api.login(customer.email)
        assert api.get("/api/v1/restaurants/mine").status_code == 403

    def test_mine_returns_own_restaurant(self, api, owner, restaurant):
        api.login(owner.email)
        assert api.get("/api/v1/restaurants/mine").get_json()["id"] == str(restaurant.id)

    def test_mine_404_when_owner_has_none(self, api, other_owner):
        api.login(other_owner.email)
        assert api.get("/api/v1/restaurants/mine").status_code == 404

    def test_owner_sees_own_orders_and_stats(self, api, owner, restaurant, order):
        api.login(owner.email)
        orders = api.get(f"/api/v1/restaurants/{restaurant.id}/orders?status=active").get_json()
        assert [o["id"] for o in orders] == [str(order.id)]
        stats = api.get(f"/api/v1/restaurants/{restaurant.id}/stats").get_json()
        assert stats["total_orders"] == 1 and stats["pending_orders"] == 1

    def test_other_owner_cannot_see_orders_stats_or_menu(self, api, other_owner, restaurant, order):
        api.login(other_owner.email)
        for suffix in ("orders", "stats", "menu"):
            resp = api.get(f"/api/v1/restaurants/{restaurant.id}/{suffix}")
            assert resp.status_code == 404, suffix

    def test_admin_can_see_any_restaurant(self, api, admin, restaurant):
        api.login(admin.email)
        assert api.get(f"/api/v1/restaurants/{restaurant.id}/menu").status_code == 200
