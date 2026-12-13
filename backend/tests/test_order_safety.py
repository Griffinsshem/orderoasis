"""Order safety: duplicate-proof checkout, safe status changes, bounded query counts, reviews."""
import threading

from sqlalchemy import event, inspect

from app.extensions import db
from app.models.order import Order, OrderStatus
from app.models.restaurant import Restaurant
from app.services import email_service
from tests.conftest import place_order_payload

URL = "/api/v1/orders/"
KEY = "checkout-attempt-0001"


def keyed(key=KEY):
    return {"headers": {"Idempotency-Key": key}}


class TestIdempotentCheckout:
    def test_same_key_returns_the_original_order(self, api, customer, restaurant, menu_item):
        api.login(customer.email)
        payload = place_order_payload(restaurant, [(menu_item, 2)])
        first = api.post(URL, payload, **keyed())
        second = api.post(URL, payload, **keyed())
        assert first.status_code == 201
        assert second.status_code == 200
        assert second.get_json()["id"] == first.get_json()["id"]
        assert Order.query.count() == 1

    def test_replay_does_not_send_a_second_confirmation_email(self, api, customer, restaurant, menu_item, outbox):
        api.login(customer.email)
        payload = place_order_payload(restaurant, [(menu_item, 2)])
        api.post(URL, payload, **keyed())
        api.post(URL, payload, **keyed())
        confirmations = [m for m in outbox if "order" in m["subject"].lower()]
        assert len(confirmations) == 1

    def test_different_keys_make_different_orders(self, api, customer, restaurant, menu_item):
        api.login(customer.email)
        payload = place_order_payload(restaurant, [(menu_item, 2)])
        api.post(URL, payload, **keyed("checkout-attempt-0001"))
        api.post(URL, payload, **keyed("checkout-attempt-0002"))
        assert Order.query.count() == 2

    def test_no_key_still_works_and_is_not_deduplicated(self, api, customer, restaurant, menu_item):
        api.login(customer.email)
        payload = place_order_payload(restaurant, [(menu_item, 2)])
        assert api.post(URL, payload).status_code == 201
        assert api.post(URL, payload).status_code == 201
        assert Order.query.count() == 2

    def test_keys_are_private_to_each_customer(self, api, make_api, customer, other_customer, restaurant, menu_item):
        payload = place_order_payload(restaurant, [(menu_item, 2)])
        api.login(customer.email)
        mine = api.post(URL, payload, **keyed())
        other = make_api()
        other.login(other_customer.email)
        theirs = other.post(URL, payload, **keyed())
        assert theirs.status_code == 201
        assert theirs.get_json()["id"] != mine.get_json()["id"]

    def test_malformed_key_is_refused(self, api, customer, restaurant, menu_item):
        api.login(customer.email)
        payload = place_order_payload(restaurant, [(menu_item, 2)])
        for bad in ("short", "x" * 65, "has spaces in it!!", "emoji-key-☃☃☃"):
            resp = api.post(URL, payload, **keyed(bad))
            assert resp.status_code == 400, bad
        assert Order.query.count() == 0

    def test_simultaneous_requests_with_one_key_make_one_order(self, app, make_api, customer, restaurant, menu_item):
        payload = place_order_payload(restaurant, [(menu_item, 2)])
        clients = [make_api() for _ in range(5)]
        for c in clients:
            c.login(customer.email)
        barrier = threading.Barrier(len(clients))
        results = []

        def go(client):
            with app.app_context():
                barrier.wait()
                results.append(client.post(URL, payload, **keyed()))
                db.session.remove()

        threads = [threading.Thread(target=go, args=(c,)) for c in clients]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        codes = sorted(r.status_code for r in results)
        assert all(c in (200, 201) for c in codes), codes
        assert codes.count(201) == 1
        assert len({r.get_json()["id"] for r in results}) == 1
        assert Order.query.count() == 1


class TestOrderLines:
    def test_repeated_dish_lines_are_merged(self, api, customer, restaurant, menu_item):
        api.login(customer.email)
        body = api.post(URL, place_order_payload(restaurant, [(menu_item, 1), (menu_item, 2)])).get_json()
        assert len(body["items"]) == 1
        assert body["items"][0]["quantity"] == 3
        assert body["subtotal"] == 1500.0

    def test_merged_quantity_is_capped(self, api, customer, restaurant, menu_item):
        api.login(customer.email)
        resp = api.post(URL, place_order_payload(restaurant, [(menu_item, 30), (menu_item, 30)]))
        assert resp.status_code == 400
        assert Order.query.count() == 0

    def test_a_missing_dish_still_rejects_the_whole_order(self, api, customer, restaurant, menu_item, make_item):
        gone = make_item(restaurant, "Gone", 900, is_available=False)
        api.login(customer.email)
        resp = api.post(URL, place_order_payload(restaurant, [(menu_item, 1), (gone, 1)]))
        assert resp.status_code == 400
        assert Order.query.count() == 0


class Statements:
    """Collect every SQL statement run inside a `with` block."""

    def __init__(self):
        self.sql = []

    def _record(self, conn, cursor, statement, *a):
        self.sql.append(statement)

    def __enter__(self):
        event.listen(db.engine, "before_cursor_execute", self._record)
        return self

    def __exit__(self, *exc):
        event.remove(db.engine, "before_cursor_execute", self._record)


class TestStatusChanges:
    def _set(self, api, order, status):
        return api.patch(f"/api/v1/orders/{order.id}/status", {"status": status})

    def test_status_change_locks_the_order_row(self, api, owner, order):
        api.login(owner.email)
        with Statements() as seen:
            assert self._set(api, order, "confirmed").status_code == 200
        assert any("FOR UPDATE" in s and "FROM orders" in s for s in seen.sql)

    def test_second_conflicting_change_is_refused(self, api, make_api, customer, owner, order):
        buyer = make_api()
        buyer.login(customer.email)
        api.login(owner.email)
        assert self._set(api, order, "confirmed").status_code == 200
        # The customer's cancel now arrives after the kitchen accepted: refused, not applied
        assert buyer.patch(f"/api/v1/orders/{order.id}/status", {"status": "cancelled"}).status_code == 400
        db.session.expire_all()
        assert Order.query.get(order.id).status == OrderStatus.CONFIRMED

    def test_timestamps_are_recorded(self, api, owner, order):
        api.login(owner.email)
        self._set(api, order, "confirmed")
        db.session.expire_all()
        assert Order.query.get(order.id).confirmed_at is not None
        for status in ("preparing", "out_for_delivery", "delivered"):
            assert self._set(api, order, status).status_code == 200
        db.session.expire_all()
        assert Order.query.get(order.id).delivered_at is not None

    def test_cancel_records_a_timestamp(self, api, customer, order):
        api.login(customer.email)
        assert self._set(api, order, "cancelled").status_code == 200
        db.session.expire_all()
        assert Order.query.get(order.id).cancelled_at is not None

    def test_malformed_order_ids_are_404_not_500(self, api, owner):
        api.login(owner.email)
        assert api.get("/api/v1/orders/not-a-uuid").status_code == 404
        assert api.patch("/api/v1/orders/not-a-uuid/status", {"status": "confirmed"}).status_code == 404
        assert api.post("/api/v1/orders/not-a-uuid/review", {"rating": 5}).status_code == 404


class TestQueryCounts:
    def test_listing_orders_does_not_grow_with_the_number_of_orders(self, api, customer, restaurant, menu_item):
        api.login(customer.email)
        payload = place_order_payload(restaurant, [(menu_item, 2)])

        def count_for_list():
            with Statements() as seen:
                resp = api.get(URL)
            assert resp.status_code == 200
            return len(seen.sql), resp.get_json()["total"]

        for i in range(2):
            api.post(URL, payload, **keyed(f"checkout-attempt-{i:04d}"))
        few, total_few = count_for_list()
        for i in range(2, 12):
            api.post(URL, payload, **keyed(f"checkout-attempt-{i:04d}"))
        many, total_many = count_for_list()
        assert (total_few, total_many) == (2, 12)
        assert many == few, f"list query count grew from {few} to {many}"
        assert many <= 8

    def test_placing_an_order_looks_dishes_up_in_one_query(self, api, customer, restaurant, make_item):
        dishes = [make_item(restaurant, f"Dish {i}", 400) for i in range(6)]
        api.login(customer.email)
        payload = place_order_payload(restaurant, [(d, 1) for d in dishes])  # reads ids before we start counting
        with Statements() as seen:
            resp = api.post(URL, payload)
        assert resp.status_code == 201
        menu_lookups = [s for s in seen.sql if "FROM menu_items" in s]
        assert len(menu_lookups) == 1


class TestSchema:
    def test_customer_orders_index_and_unique_key_exist(self, app):
        insp = inspect(db.engine)
        names = {i["name"]: i["column_names"] for i in insp.get_indexes("orders")}
        assert names["ix_orders_customer_created"] == ["customer_id", "created_at"]
        uniques = {u["name"]: u["column_names"] for u in insp.get_unique_constraints("orders")}
        assert uniques["uq_orders_customer_idempotency_key"] == ["customer_id", "idempotency_key"]


class TestReviews:
    def _delivered(self, order):
        order.status = OrderStatus.DELIVERED
        db.session.commit()

    def test_review_is_saved_and_updates_the_restaurant_rating(self, api, customer, restaurant, order):
        self._delivered(order)
        api.login(customer.email)
        resp = api.post(f"/api/v1/orders/{order.id}/review", {"rating": 4, "comment": "Good"})
        assert resp.status_code == 201, resp.get_json()
        db.session.expire_all()
        r = Restaurant.query.get(restaurant.id)
        assert r.review_count == 1
        assert float(r.rating) == 4.0

    def test_second_review_for_the_same_order_is_refused(self, api, customer, order):
        self._delivered(order)
        api.login(customer.email)
        assert api.post(f"/api/v1/orders/{order.id}/review", {"rating": 4}).status_code == 201
        assert api.post(f"/api/v1/orders/{order.id}/review", {"rating": 5}).status_code == 409

    def test_cannot_review_an_undelivered_or_foreign_order(self, api, customer, other_customer, order):
        api.login(customer.email)
        assert api.post(f"/api/v1/orders/{order.id}/review", {"rating": 4}).status_code == 400
        self._delivered(order)
        api.login(other_customer.email)
        assert api.post(f"/api/v1/orders/{order.id}/review", {"rating": 4}).status_code == 403
