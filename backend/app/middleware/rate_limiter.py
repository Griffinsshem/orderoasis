"""
Rate-limiting helpers on top of Flask-Limiter.
Stricter limits for auth endpoints, looser for read-only.
"""
from app.extensions import limiter

# Reusable limit decorators
auth_limit = limiter.limit("10 per minute")
login_limit = limiter.limit("5 per minute")
register_limit = limiter.limit("3 per minute")
password_reset_limit = limiter.limit("3 per hour")
api_limit = limiter.limit("120 per minute")
