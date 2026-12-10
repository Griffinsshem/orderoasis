"""Registration, login, session cookies, CSRF and logout."""
from app.models.user import User
from tests.conftest import PASSWORD

REGISTER = {
    "email": "new@example.com",
    "first_name": "New",
    "last_name": "Person",
    "password": "Str0ng!Passw0rd",
    "password_confirm": "Str0ng!Passw0rd",
}


class TestRegister:
    def test_creates_unverified_customer(self, api):
        resp = api.post("/api/v1/auth/register", REGISTER)
        assert resp.status_code == 201
        user = User.query.filter_by(email="new@example.com").one()
        assert user.role.value == "customer"
        assert user.is_verified is False
        assert user.password_hash != REGISTER["password"]

    def test_rejects_weak_password(self, api):
        weak = {**REGISTER, "password": "short", "password_confirm": "short"}
        assert api.post("/api/v1/auth/register", weak).status_code == 422

    def test_rejects_mismatched_confirmation(self, api):
        bad = {**REGISTER, "password_confirm": "Different!Passw0rd"}
        assert api.post("/api/v1/auth/register", bad).status_code == 422

    def test_rejects_duplicate_email(self, api, customer):
        resp = api.post("/api/v1/auth/register", {**REGISTER, "email": customer.email})
        assert resp.status_code == 409

    def test_cannot_choose_own_role(self, api):
        resp = api.post("/api/v1/auth/register", {**REGISTER, "role": "admin"})
        user = User.query.filter_by(email="new@example.com").first()
        assert user is None or user.role.value == "customer"
        assert resp.status_code in (201, 422)


class TestLogin:
    def test_success_sets_session_and_csrf_cookies(self, api, customer):
        resp = api.post("/api/v1/auth/login", {"email": customer.email, "password": PASSWORD})
        assert resp.status_code == 200
        assert resp.get_json()["user"]["email"] == customer.email
        set_cookie = " ".join(resp.headers.getlist("Set-Cookie"))
        assert "access_token_cookie=" in set_cookie and "HttpOnly" in set_cookie
        assert "csrf_access_token=" in set_cookie
        assert "password" not in resp.get_data(as_text=True).lower()

    def test_wrong_password(self, api, customer):
        resp = api.post("/api/v1/auth/login", {"email": customer.email, "password": "Wrong!Passw0rd1"})
        assert resp.status_code == 401

    def test_unknown_email_gets_same_error_as_wrong_password(self, api, customer):
        a = api.post("/api/v1/auth/login", {"email": "nobody@test.com", "password": PASSWORD})
        b = api.post("/api/v1/auth/login", {"email": customer.email, "password": "Wrong!Passw0rd1"})
        assert a.status_code == b.status_code == 401
        assert a.get_json() == b.get_json()

    def test_unverified_email_cannot_log_in(self, api, make_user):
        user = make_user("unverified@test.com", verified=False)
        resp = api.post("/api/v1/auth/login", {"email": user.email, "password": PASSWORD})
        assert resp.status_code == 403

    def test_account_locks_after_repeated_failures(self, api, customer):
        for _ in range(10):
            api.post("/api/v1/auth/login", {"email": customer.email, "password": "Wrong!Passw0rd1"})
        # Even the correct password is refused while the account is locked.
        resp = api.post("/api/v1/auth/login", {"email": customer.email, "password": PASSWORD})
        assert resp.status_code == 423

    def test_deleted_user_cannot_log_in(self, api, customer):
        customer.soft_delete()
        from app.extensions import db
        db.session.commit()
        resp = api.post("/api/v1/auth/login", {"email": customer.email, "password": PASSWORD})
        assert resp.status_code == 401


class TestSession:
    def test_me_requires_login(self, api):
        assert api.get("/api/v1/auth/me").status_code == 401

    def test_me_returns_current_user(self, api, customer):
        api.login(customer.email)
        body = api.get("/api/v1/auth/me").get_json()
        assert body["email"] == customer.email
        assert body["role"] == "customer"
        assert "password_hash" not in body

    def test_state_changing_request_needs_csrf_header(self, api, customer):
        api.login(customer.email)
        resp = api.client.patch(
            "/api/v1/users/profile", json={"first_name": "Hacked"}, base_url="https://localhost"
        )
        assert resp.status_code == 401  # no X-CSRF-TOKEN header sent

    def test_profile_update_with_csrf(self, api, customer):
        api.login(customer.email)
        resp = api.patch("/api/v1/users/profile", {"first_name": "Wanjiru"})
        assert resp.status_code == 200
        assert resp.get_json()["first_name"] == "Wanjiru"


class TestLogout:
    def test_logout_ends_session(self, api, customer):
        api.login(customer.email)
        assert api.post("/api/v1/auth/logout").status_code == 200
        assert api.get("/api/v1/auth/me").status_code == 401

    def test_logout_works_without_a_valid_session(self, api):
        """Regression: an expired session used to make sign-out fail with 401."""
        resp = api.post("/api/v1/auth/logout")
        assert resp.status_code == 200
        cleared = " ".join(resp.headers.getlist("Set-Cookie"))
        assert "access_token_cookie=;" in cleared

    def test_logout_with_garbage_cookie_still_clears_it(self, api):
        api.client.set_cookie("access_token_cookie", "not-a-jwt", domain="localhost")
        resp = api.post("/api/v1/auth/logout")
        assert resp.status_code == 200
