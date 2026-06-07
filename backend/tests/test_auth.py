"""
test_auth.py — Authentication Endpoint Tests
"""

import json
import pytest


class TestRegister:
    """Tests for POST /api/auth/register"""

    def test_register_success(self, client, db_session):
        """Valid registration returns 201 with user data."""
        response = client.post(
            "/api/auth/register",
            data=json.dumps({
                "full_name": "Test User",
                "email": "test@orderoasis.com",
                "password": "MySecret@123",
                "role": "customer"
            }),
            content_type="application/json"
        )
        assert response.status_code == 201
        data = response.get_json()
        assert "user" in data
        assert data["user"]["email"] == "test@orderoasis.com"
        assert data["user"]["role"] == "customer"
        # Password must never appear in response
        assert "password" not in str(data)
        assert "password_hash" not in str(data)

    def test_register_duplicate_email(self, client, db_session):
        """Duplicate email returns 409."""
        payload = {
            "full_name": "Test User",
            "email": "duplicate@orderoasis.com",
            "password": "MySecret@123",
        }
        client.post("/api/auth/register", data=json.dumps(payload), content_type="application/json")
        response = client.post("/api/auth/register", data=json.dumps(payload), content_type="application/json")
        assert response.status_code == 409

    def test_register_weak_password(self, client, db_session):
        """Weak password is rejected at schema level with 400."""
        response = client.post(
            "/api/auth/register",
            data=json.dumps({
                "full_name": "Test",
                "email": "weak@test.com",
                "password": "weak"
            }),
            content_type="application/json"
        )
        assert response.status_code == 400
        data = response.get_json()
        assert "password" in data.get("messages", {})

    def test_register_invalid_email(self, client, db_session):
        """Invalid email format returns 400."""
        response = client.post(
            "/api/auth/register",
            data=json.dumps({
                "full_name": "Test",
                "email": "not-an-email",
                "password": "MySecret@123"
            }),
            content_type="application/json"
        )
        assert response.status_code == 400

    def test_register_admin_role_blocked(self, client, db_session):
        """Self-assigning admin role is rejected."""
        response = client.post(
            "/api/auth/register",
            data=json.dumps({
                "full_name": "Hacker",
                "email": "hacker@test.com",
                "password": "MySecret@123",
                "role": "admin"
            }),
            content_type="application/json"
        )
        assert response.status_code == 400


class TestLogin:
    """Tests for POST /api/auth/login"""

    def test_login_success(self, client, db_session):
        """Valid credentials return 200 with user data."""
        # Register first
        client.post(
            "/api/auth/register",
            data=json.dumps({
                "full_name": "Login Test",
                "email": "logintest@orderoasis.com",
                "password": "MySecret@123"
            }),
            content_type="application/json"
        )
        # Login
        response = client.post(
            "/api/auth/login",
            data=json.dumps({
                "email": "logintest@orderoasis.com",
                "password": "MySecret@123"
            }),
            content_type="application/json"
        )
        assert response.status_code == 200
        data = response.get_json()
        assert "user" in data
        assert data["user"]["email"] == "logintest@orderoasis.com"

    def test_login_wrong_password(self, client, db_session):
        """Wrong password returns 401 with vague message."""
        client.post(
            "/api/auth/register",
            data=json.dumps({
                "full_name": "Wrong Pass",
                "email": "wrongpass@orderoasis.com",
                "password": "MySecret@123"
            }),
            content_type="application/json"
        )
        response = client.post(
            "/api/auth/login",
            data=json.dumps({
                "email": "wrongpass@orderoasis.com",
                "password": "WrongPassword@1"
            }),
            content_type="application/json"
        )
        assert response.status_code == 401
        data = response.get_json()
        # Must be vague — no "wrong password" confirmation
        assert "Invalid" in data.get("message", "")

    def test_login_nonexistent_email(self, client, db_session):
        """Non-existent email returns same 401 as wrong password."""
        response = client.post(
            "/api/auth/login",
            data=json.dumps({
                "email": "nobody@orderoasis.com",
                "password": "MySecret@123"
            }),
            content_type="application/json"
        )
        assert response.status_code == 401


class TestHealthCheck:
    """Tests for GET /api/health"""

    def test_health_check(self, client):
        """Health endpoint returns 200."""
        response = client.get("/api/health")
        assert response.status_code == 200
        data = response.get_json()
        assert data["status"] == "healthy"
        assert data["app"] == "OrderOasis API"
