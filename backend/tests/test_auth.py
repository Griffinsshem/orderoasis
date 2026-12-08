"""Tests for authentication endpoints — register, login, refresh, logout."""
import pytest
from tests.conftest import make_user, login, auth_headers


class TestRegister:
    def test_register_success(self, client, db):
        resp = client.post("/api/auth/register", json={
            "email": "new@example.com",
            "password": "SecurePass1!",
            "first_name": "New",
            "last_name": "User",
        })
        assert resp.status_code == 201
        data = resp.get_json()
        assert data["user"]["email"] == "new@example.com"
        assert data["user"]["role"] == "customer"
        assert "password" not in data["user"]
        assert "password_hash" not in data["user"]

    def test_register_duplicate_email(self, client, db):
        payload = {
            "email": "dup@example.com",
            "password": "SecurePass1!",
            "first_name": "A",
            "last_name": "B",
        }
        client.post("/api/auth/register", json=payload)
        resp = client.post("/api/auth/register", json=payload)
        assert resp.status_code == 409

    def test_register_weak_password(self, client, db):
        resp = client.post("/api/auth/register", json={
            "email": "weak@example.com",
            "password": "123",
            "first_name": "W",
            "last_name": "P",
        })
        assert resp.status_code == 422

    def test_register_missing_fields(self, client, db):
        resp = client.post("/api/auth/register", json={"email": "nopw@example.com"})
        assert resp.status_code == 422

    def test_register_invalid_email(self, client, db):
        resp = client.post("/api/auth/register", json={
            "email": "not-an-email",
            "password": "SecurePass1!",
            "first_name": "X",
            "last_name": "Y",
        })
        assert resp.status_code == 422


class TestLogin:
    def test_login_success(self, client, customer):
        resp = client.post("/api/auth/login", json={
            "email": customer.email,
            "password": "Password123!",
        })
        assert resp.status_code == 200
        data = resp.get_json()
        assert "access_token" in data
        assert data["user"]["email"] == customer.email

    def test_login_wrong_password(self, client, customer):
        resp = client.post("/api/auth/login", json={
            "email": customer.email,
            "password": "WrongPass999!",
        })
        assert resp.status_code == 401

    def test_login_nonexistent_email(self, client, db):
        resp = client.post("/api/auth/login", json={
            "email": "ghost@nowhere.com",
            "password": "Password123!",
        })
        assert resp.status_code == 401

    def test_login_missing_fields(self, client, db):
        resp = client.post("/api/auth/login", json={"email": "x@x.com"})
        assert resp.status_code == 422

    def test_login_inactive_account(self, client, db):
        u = make_user(db, email="inactive@test.com", role="customer")
        u.is_active = False
        db.session.commit()
        resp = client.post("/api/auth/login", json={
            "email": "inactive@test.com",
            "password": "Password123!",
        })
        assert resp.status_code == 403

    def test_login_response_hides_sensitive_fields(self, client, customer):
        resp = client.post("/api/auth/login", json={
            "email": customer.email,
            "password": "Password123!",
        })
        user_data = resp.get_json().get("user", {})
        assert "password" not in user_data
        assert "password_hash" not in user_data


class TestLogout:
    def test_logout_success(self, client, customer):
        token = login(client, customer.email)
        resp = client.post(
            "/api/auth/logout",
            headers=auth_headers(token),
        )
        assert resp.status_code == 200

    def test_logout_requires_auth(self, client, db):
        resp = client.post("/api/auth/logout")
        assert resp.status_code == 401

    def test_revoked_token_rejected(self, client, customer):
        token = login(client, customer.email)
        client.post("/api/auth/logout", headers=auth_headers(token))
        # Try to use the revoked token on a protected route
        resp = client.get("/api/auth/me", headers=auth_headers(token))
        assert resp.status_code == 401


class TestMe:
    def test_me_authenticated(self, client, customer):
        token = login(client, customer.email)
        resp = client.get("/api/auth/me", headers=auth_headers(token))
        assert resp.status_code == 200
        assert resp.get_json()["email"] == customer.email

    def test_me_unauthenticated(self, client, db):
        resp = client.get("/api/auth/me")
        assert resp.status_code == 401


class TestRateLimit:
    """Brute-force protection — only run when rate-limiting is active."""

    @pytest.mark.skipif(True, reason="Rate limiting disabled in test config")
    def test_login_rate_limit(self, client, db):
        for _ in range(10):
            client.post("/api/auth/login", json={
                "email": "x@x.com",
                "password": "wrong",
            })
        resp = client.post("/api/auth/login", json={
            "email": "x@x.com",
            "password": "wrong",
        })
        assert resp.status_code == 429
