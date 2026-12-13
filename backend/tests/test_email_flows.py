"""Sign-up emails: Resend transport, verification, resend, and single-use password reset."""
import io
import json
import re
import urllib.error

import pytest

from app.extensions import db
from app.models.user import User
from app.services import email_service

STRONG = "Str0ng!Passw0rd"
REGISTER = {
    "email": "new@example.com",
    "password": STRONG,
    "password_confirm": STRONG,
    "first_name": "New",
    "last_name": "Person",
}


def token_from(mail):
    """Pull the token out of the link inside an email body."""
    match = re.search(r"token=([^\s]+)", mail["body"])
    assert match, mail["body"]
    return match.group(1)


class TestResendTransport:
    def test_posts_expected_request(self, app, monkeypatch):
        captured = {}

        class FakeResponse:
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def read(self): return b"{}"

        def fake_urlopen(req, timeout):
            captured["url"] = req.full_url
            captured["auth"] = req.get_header("Authorization")
            captured["agent"] = req.get_header("User-agent")
            captured["body"] = json.loads(req.data)
            captured["timeout"] = timeout
            return FakeResponse()

        monkeypatch.setattr(email_service.urllib.request, "urlopen", fake_urlopen)
        email_service._post_resend("re_abc", "OrderOasis <onboarding@resend.dev>", "Hi", "a@b.co", "text")
        assert captured["url"] == "https://api.resend.com/emails"
        assert captured["auth"] == "Bearer re_abc"
        assert captured["agent"]
        assert captured["body"] == {
            "from": "OrderOasis <onboarding@resend.dev>", "to": ["a@b.co"], "subject": "Hi", "text": "text",
        }
        assert captured["timeout"] == 10

    def test_http_error_is_reported_without_leaking_the_key(self, app, monkeypatch):
        def boom(req, timeout):
            raise urllib.error.HTTPError(req.full_url, 403, "Forbidden", {}, io.BytesIO(b'{"message":"domain not verified"}'))

        monkeypatch.setattr(email_service.urllib.request, "urlopen", boom)
        with pytest.raises(RuntimeError) as err:
            email_service._post_resend("re_secret", "x@y.z", "s", "a@b.co", "b")
        assert "403" in str(err.value) and "domain not verified" in str(err.value)
        assert "re_secret" not in str(err.value)

    def test_delivery_failure_never_raises(self, app, monkeypatch):
        monkeypatch.setitem(app.config, "RESEND_API_KEY", "re_test_key")
        monkeypatch.setattr(email_service, "_post_resend", lambda *a: (_ for _ in ()).throw(RuntimeError("down")))
        email_service._deliver(app, "s", "a@b.co", "b")  # must not raise

    def test_skipped_when_nothing_configured(self, app, monkeypatch):
        monkeypatch.setitem(app.config, "RESEND_API_KEY", "")
        monkeypatch.setitem(app.config, "MAIL_PASSWORD", "")
        calls = []
        monkeypatch.setattr(email_service, "_post_resend", lambda *a: calls.append(a))
        email_service._send("s", "a@b.co", "b")
        assert calls == []


class TestVerification:
    def test_register_sends_link_to_the_configured_site(self, api, outbox):
        assert api.post("/api/v1/auth/register", REGISTER).status_code == 201
        assert len(outbox) == 1
        mail = outbox[0]
        assert mail["to"] == "new@example.com"
        assert "https://shop.example/verify-email?token=" in mail["body"]

    def test_full_register_verify_login(self, api, outbox):
        api.post("/api/v1/auth/register", REGISTER)
        blocked = api.post("/api/v1/auth/login", {"email": REGISTER["email"], "password": STRONG})
        assert blocked.status_code == 403
        assert blocked.get_json()["code"] == "email_not_verified"

        ok = api.get(f"/api/v1/auth/verify-email?token={token_from(outbox[0])}")
        assert ok.status_code == 200
        assert api.post("/api/v1/auth/login", {"email": REGISTER["email"], "password": STRONG}).status_code == 200

    def test_verification_link_second_use_is_refused_cleanly(self, api, outbox):
        api.post("/api/v1/auth/register", REGISTER)
        link = f"/api/v1/auth/verify-email?token={token_from(outbox[0])}"
        assert api.get(link).status_code == 200
        again = api.get(link)
        assert again.status_code == 400
        assert again.get_json()["code"] == "already_verified"

    def test_tampered_verification_token_is_rejected(self, api, outbox):
        api.post("/api/v1/auth/register", REGISTER)
        token = token_from(outbox[0])
        assert api.get(f"/api/v1/auth/verify-email?token={token[:-4]}beef").status_code == 400

    def test_other_wrong_credentials_have_no_code(self, api, customer):
        resp = api.post("/api/v1/auth/login", {"email": customer.email, "password": "Wrong!Passw0rd1"})
        assert resp.status_code == 401 and "code" not in resp.get_json()


class TestResendVerification:
    def test_resends_for_unverified_account(self, api, outbox):
        api.post("/api/v1/auth/register", REGISTER)
        outbox.clear()
        resp = api.post("/api/v1/auth/resend-verification", {"email": REGISTER["email"]})
        assert resp.status_code == 200
        assert len(outbox) == 1
        # the new link actually verifies the account
        assert api.get(f"/api/v1/auth/verify-email?token={token_from(outbox[0])}").status_code == 200

    def test_same_answer_for_unknown_and_verified_accounts(self, api, outbox, customer):
        unknown = api.post("/api/v1/auth/resend-verification", {"email": "nobody@example.com"})
        verified = api.post("/api/v1/auth/resend-verification", {"email": customer.email})
        assert unknown.status_code == verified.status_code == 200
        assert unknown.get_json() == verified.get_json()
        assert outbox == []

    def test_rejects_malformed_email(self, api):
        assert api.post("/api/v1/auth/resend-verification", {"email": "nope"}).status_code == 422

    def test_deleted_account_gets_nothing(self, api, outbox):
        api.post("/api/v1/auth/register", REGISTER)
        outbox.clear()
        User.query.filter_by(email=REGISTER["email"]).one().soft_delete()
        db.session.commit()
        api.post("/api/v1/auth/resend-verification", {"email": REGISTER["email"]})
        assert outbox == []


class TestPasswordReset:
    NEW = "N3w!Passw0rd#2"

    def request_reset(self, api, email):
        return api.post("/api/v1/auth/password/reset-request", {"email": email})

    def test_reset_email_links_to_the_configured_site(self, api, outbox, customer):
        self.request_reset(api, customer.email)
        assert len(outbox) == 1
        assert "https://shop.example/reset-password?token=" in outbox[0]["body"]

    def test_unknown_email_gets_same_answer_and_no_mail(self, api, outbox, customer):
        known = self.request_reset(api, customer.email)
        outbox.clear()
        unknown = self.request_reset(api, "ghost@example.com")
        assert known.status_code == unknown.status_code == 200
        assert known.get_json() == unknown.get_json()
        assert outbox == []

    def test_reset_changes_password_and_link_works_only_once(self, api, outbox, customer):
        self.request_reset(api, customer.email)
        token = token_from(outbox[0])

        assert api.get(f"/api/v1/auth/password/reset-check?token={token}").status_code == 200

        first = api.post("/api/v1/auth/password/reset", {"token": token, "new_password": self.NEW, "new_password_confirm": self.NEW})
        assert first.status_code == 200, first.get_json()

        assert api.get(f"/api/v1/auth/password/reset-check?token={token}").status_code == 400

        again = api.post("/api/v1/auth/password/reset", {"token": token, "new_password": "An0ther!Passw0rd9", "new_password_confirm": "An0ther!Passw0rd9"})
        assert again.status_code == 400

        assert api.post("/api/v1/auth/login", {"email": customer.email, "password": self.NEW}).status_code == 200
        assert api.post("/api/v1/auth/login", {"email": customer.email, "password": STRONG}).status_code == 401

    def test_reset_check_rejects_garbage_and_missing_tokens(self, api):
        assert api.get("/api/v1/auth/password/reset-check").status_code == 400
        assert api.get("/api/v1/auth/password/reset-check?token=a.b.c.d").status_code == 400

    def test_link_dies_when_password_changes_another_way(self, api, outbox, customer):
        self.request_reset(api, customer.email)
        token = token_from(outbox[0])
        user = db.session.get(User, customer.id)
        user.set_password("Different!Passw0rd7")
        db.session.commit()
        resp = api.post("/api/v1/auth/password/reset", {"token": token, "new_password": self.NEW, "new_password_confirm": self.NEW})
        assert resp.status_code == 400

    def test_tampered_or_garbage_tokens_are_rejected(self, api, outbox, customer):
        self.request_reset(api, customer.email)
        token = token_from(outbox[0])
        for bad in (token[:-4] + "beef", "garbage", "a.b.c.d", ""):
            resp = api.post("/api/v1/auth/password/reset", {"token": bad, "new_password": self.NEW, "new_password_confirm": self.NEW})
            assert resp.status_code in (400, 422), bad

    def test_verification_token_cannot_reset_a_password(self, api, outbox):
        api.post("/api/v1/auth/register", REGISTER)
        token = token_from(outbox[0])  # an email-verify token
        resp = api.post("/api/v1/auth/password/reset", {"token": token, "new_password": self.NEW, "new_password_confirm": self.NEW})
        assert resp.status_code == 400


class TestVerificationSwitchedOff:
    """REQUIRE_EMAIL_VERIFICATION=false: demo mode, sign in right after registering."""

    @pytest.fixture(autouse=True)
    def _off(self, app, monkeypatch):
        monkeypatch.setitem(app.config, "REQUIRE_EMAIL_VERIFICATION", False)

    REG = {"first_name": "Demo", "last_name": "Visitor", "email": "visitor@example.com",
           "password": STRONG, "password_confirm": STRONG}

    def test_register_then_login_with_no_email(self, api, outbox):
        resp = api.post("/api/v1/auth/register", self.REG)
        assert resp.status_code == 201
        assert resp.get_json()["email_verification_required"] is False
        assert outbox == []
        assert api.post("/api/v1/auth/login", {"email": self.REG["email"], "password": STRONG}).status_code == 200

    def test_accounts_created_earlier_and_still_unverified_can_log_in(self, api, make_user):
        make_user("stuck@example.com", verified=False)
        assert api.post("/api/v1/auth/login", {"email": "stuck@example.com", "password": STRONG}).status_code == 200

    def test_wrong_password_is_still_refused(self, api):
        api.post("/api/v1/auth/register", self.REG)
        assert api.post("/api/v1/auth/login", {"email": self.REG["email"], "password": "Wr0ng!Passw0rd"}).status_code == 401


class TestVerificationDefaultsToOn:
    def test_default_is_required(self, app, api, outbox):
        assert app.config["REQUIRE_EMAIL_VERIFICATION"] is True
        resp = api.post("/api/v1/auth/register", TestVerificationSwitchedOff.REG)
        assert resp.get_json()["email_verification_required"] is True
        assert len(outbox) == 1
