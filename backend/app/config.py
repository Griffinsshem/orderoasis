"""
Application configuration with strict environment-variable enforcement.
Every secret crashes at startup if missing — no silent defaults in production.
"""
import os
from datetime import timedelta



def _require(key: str) -> str:
    """Crash immediately if a required secret is absent."""
    value = os.environ.get(key)
    if not value:
        raise RuntimeError(
            f"[OrderOasis] Missing required environment variable: {key}\n"
            f"  Generate one with: openssl rand -hex 64\n"
            f"  Then set it in backend/.env"
        )
    return value


class BaseConfig:
    # ── Core ────────────────────────────────────────────────────────────────
    TESTING = False
    DEBUG = False
    JSON_SORT_KEYS = False

    # ── Database ─────────────────────────────────────────────────────────────
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_size": 10,
        "pool_recycle": 300,
        "pool_pre_ping": True,
        "max_overflow": 20,
    }

    # ── JWT (httpOnly cookies only — never localStorage) ───────────────────
    JWT_TOKEN_LOCATION = ["cookies"]
    JWT_COOKIE_SECURE = True
    JWT_COOKIE_SAMESITE = "Strict"
    JWT_COOKIE_CSRF_PROTECT = True
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=15)
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=7)

    # ── Rate limiting ─────────────────────────────────────────────────────
    RATELIMIT_DEFAULT = "200 per hour"
    # Flask-Limiter 3.x reads RATELIMIT_STORAGE_URI (the old *_URL name is ignored).
    # Falls back to per-process memory when no usable Redis is configured.
    # (create_app() sets the real value once it knows the environment.)
    RATELIMIT_STORAGE_URI = "memory://"
    # A Redis outage must never turn into 500s: swallow storage errors and use
    # in-memory counters meanwhile.
    RATELIMIT_SWALLOW_ERRORS = True
    RATELIMIT_IN_MEMORY_FALLBACK_ENABLED = True
    RATELIMIT_STRATEGY = "fixed-window"

    # ── CORS ──────────────────────────────────────────────────────────────
    CORS_ORIGINS = os.environ.get(
        "ALLOWED_ORIGINS", "http://localhost:3000"
    ).split(",")
    CORS_SUPPORTS_CREDENTIALS = True

    # ── Mail (SendGrid) ───────────────────────────────────────────────────
    MAIL_SERVER = "smtp.sendgrid.net"
    MAIL_PORT = 587
    MAIL_USE_TLS = True
    MAIL_USERNAME = "apikey"
    MAIL_DEFAULT_SENDER = os.environ.get("MAIL_DEFAULT_SENDER", "noreply@orderoasis.com")
    # Preferred transport: Resend's HTTP API (works on hosts that block SMTP).
    # When RESEND_API_KEY is empty, the SMTP settings above are used instead.
    RESEND_API_KEY = os.environ.get("RESEND_API_KEY", "")
    # Public address of the website; used to build links inside emails.
    FRONTEND_URL = os.environ.get("FRONTEND_URL", "http://localhost:3000").rstrip("/")
    # "Try the demo" on the login page. Leave both empty to switch the feature off.
    DEMO_CUSTOMER_EMAIL = os.environ.get("DEMO_CUSTOMER_EMAIL", "").strip().lower()
    DEMO_OWNER_EMAIL = os.environ.get("DEMO_OWNER_EMAIL", "").strip().lower()
    # Set REQUIRE_EMAIL_VERIFICATION=false (e.g. a demo without a verified mail domain)
    # to let people sign in straight after registering. Anything else keeps it on.
    REQUIRE_EMAIL_VERIFICATION = (
        os.environ.get("REQUIRE_EMAIL_VERIFICATION", "true").strip().lower() != "false"
    )

    # ── Pagination ────────────────────────────────────────────────────────
    DEFAULT_PAGE_SIZE = 20
    MAX_PAGE_SIZE = 100

    # ── Account security ──────────────────────────────────────────────────
    MAX_LOGIN_ATTEMPTS = 10
    LOCKOUT_DURATION_MINUTES = 30
    EMAIL_TOKEN_TTL = 86400       # 24 hours
    PASSWORD_RESET_TTL = 3600     # 1 hour
    TWO_FA_TIMEOUT = 300          # 5 minutes


class DevelopmentConfig(BaseConfig):
    DEBUG = True
    JWT_COOKIE_SECURE = False      # Allow HTTP in dev
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", "postgresql://oasis:oasis@localhost:5432/orderoasis_dev"
    )
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-change-in-production")
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "dev-jwt-secret-change")
    MAIL_PASSWORD = os.environ.get("SENDGRID_API_KEY", "")


class TestingConfig(BaseConfig):
    TESTING = True
    DEBUG = True
    JWT_COOKIE_SECURE = False
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "TEST_DATABASE_URL", "postgresql://oasis:oasis@localhost:5432/orderoasis_test"
    )
    SECRET_KEY = "test-secret-key-not-for-production"
    JWT_SECRET_KEY = "test-jwt-secret-not-for-production"
    MAIL_PASSWORD = "test-sendgrid-key"
    RATELIMIT_ENABLED = False
    WTF_CSRF_ENABLED = False


class ProductionConfig(BaseConfig):
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "")
    SECRET_KEY = os.environ.get("SECRET_KEY", "")
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "")
    MAIL_PASSWORD = os.environ.get("SENDGRID_API_KEY", "")

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)

    @classmethod
    def validate(cls):
        """Call this after app creation in production to enforce required vars."""
        for key in ("DATABASE_URL", "SECRET_KEY", "JWT_SECRET_KEY", "SENDGRID_API_KEY"):
            _require(key)


_config_map = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


def get_config(env: str = "development") -> type:
    cfg = _config_map.get(env)
    if cfg is None:
        raise ValueError(f"Unknown FLASK_ENV: {env!r}")
    return cfg
