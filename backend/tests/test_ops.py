"""Operational helpers: Redis selection, limiter storage, admin CLI, seed guard."""
import subprocess
import sys
from pathlib import Path

import pytest

from app.models.user import User
from app.redis_client import get_redis_url

BACKEND = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize(
    "env,url,expected",
    [
        ("testing", "redis://cache.example:6379/0", None),
        ("production", "", None),
        ("production", "redis://localhost:6379/0", None),  # leftover placeholder
        ("production", "redis://127.0.0.1:6379/0", None),
        ("production", "rediss://default:x@good.upstash.io:6379", "rediss://default:x@good.upstash.io:6379"),
        ("development", "", "redis://localhost:6379/0"),
        ("development", "redis://localhost:6379/1", "redis://localhost:6379/1"),
    ],
)
def test_redis_url_selection(monkeypatch, env, url, expected):
    monkeypatch.setenv("FLASK_ENV", env)
    monkeypatch.setenv("REDIS_URL", url)
    assert get_redis_url() == expected


def test_limiter_uses_memory_without_redis(app):
    assert app.config["RATELIMIT_STORAGE_URI"] == "memory://"
    assert app.config["RATELIMIT_SWALLOW_ERRORS"] is True


def test_cli_set_password_and_disable(app, customer):
    runner = app.test_cli_runner()
    email = customer.email

    weak = runner.invoke(args=["users", "set-password", email], input="short\nshort\n")
    assert weak.exit_code != 0 and "too weak" in weak.output

    ok = runner.invoke(args=["users", "set-password", email], input="N3w!Passw0rd#x\nN3w!Passw0rd#x\n")
    assert ok.exit_code == 0, ok.output
    from app.extensions import db
    user = db.session.get(User, customer.id)
    assert user.check_password("N3w!Passw0rd#x")

    res = runner.invoke(args=["users", "disable", email])
    assert res.exit_code == 0
    db.session.refresh(user)
    assert user.deleted_at is not None and user.is_active is False

    missing = runner.invoke(args=["users", "disable", "nobody@example.com"])
    assert missing.exit_code != 0


def test_seed_refuses_remote_database():
    env = {"PATH": "/usr/bin:/bin", "DATABASE_URL": "postgresql://u:p@ep-x.neon.tech/db",
           "FLASK_ENV": "development", "SECRET_KEY": "x", "JWT_SECRET_KEY": "x"}
    out = subprocess.run([sys.executable, "seed.py"], cwd=BACKEND, env=env,
                         capture_output=True, text=True, timeout=60)
    assert out.returncode != 0
    assert "Refusing to seed" in (out.stderr + out.stdout)
