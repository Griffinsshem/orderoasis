"""
One place that decides whether Redis is usable and hands out a single shared client.

Redis backs two things: the JWT blocklist (so logout can revoke a token) and the
rate-limiter counters. Both must keep working when Redis is absent, so:

* In production a missing, empty or localhost REDIS_URL means "no Redis". A
  localhost URL there is almost always a leftover placeholder, and pointing at it
  would make every request wait on a connection that can never succeed.
* In development the usual local default (redis://localhost:6379/0) is allowed.
* In testing there is no Redis at all.
"""
import os
from typing import Optional
from urllib.parse import urlparse

_LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}
_client = None
_client_url: Optional[str] = None


def get_redis_url(env: Optional[str] = None) -> Optional[str]:
    """Return a usable Redis URL, or None when Redis should not be used."""
    env = env or os.environ.get("FLASK_ENV", "development")
    if env == "testing":
        return None
    url = os.environ.get("REDIS_URL", "").strip()
    if not url:
        return "redis://localhost:6379/0" if env == "development" else None
    host = (urlparse(url).hostname or "").lower()
    if env == "production" and host in _LOCAL_HOSTS:
        return None
    return url


def get_redis():
    """Shared Redis client (one connection pool per process), or None if unusable."""
    global _client, _client_url
    url = get_redis_url()
    if url is None:
        return None
    if _client is None or _client_url != url:
        import redis as redis_lib

        _client = redis_lib.from_url(
            url,
            decode_responses=True,
            socket_connect_timeout=2,
            socket_timeout=2,
        )
        _client_url = url
    return _client
