"""
OrderOasis Flask application factory.
"""
import os
import logging
from dotenv import load_dotenv

# Load .env before anything else so config picks up DATABASE_URL etc.
load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))
from flask import Flask, jsonify
from flask_jwt_extended import JWTManager

from .config import DevelopmentConfig, ProductionConfig, TestingConfig
from .extensions import db, migrate, jwt, limiter, cors, mail
from .utils.logger import configure_logging
from .utils.security import check_jwt_blocklist

_ENV_MAP = {
    "production": ProductionConfig,
    "testing": TestingConfig,
    "development": DevelopmentConfig,
}


def create_app(env: str | None = None) -> Flask:
    """
    Create and configure the Flask application.

    Args:
        env: One of 'development', 'testing', 'production'.
             Falls back to FLASK_ENV environment variable, then 'development'.
    """
    env = env or os.environ.get("FLASK_ENV", "development")
    config_class = _ENV_MAP.get(env, DevelopmentConfig)

    # Configure structured logging before anything else
    configure_logging(level=config_class.LOG_LEVEL if hasattr(config_class, "LOG_LEVEL") else "INFO")
    logger = logging.getLogger(__name__)
    logger.info("Starting OrderOasis", extra={"env": env})

    app = Flask(__name__)
    app.url_map.strict_slashes = False  # accept /restaurants and /restaurants/ without a 308 redirect
    app.config.from_object(config_class)
    from app.redis_client import get_redis_url
    app.config["RATELIMIT_STORAGE_URI"] = get_redis_url(env) or "memory://"

    # Behind Vercel + Render proxies the real client IP is in X-Forwarded-For.
    # Without this every user shares one IP and one rate-limit bucket.
    hops = int(os.environ.get("TRUSTED_PROXY_HOPS", "0"))
    if hops > 0:
        from werkzeug.middleware.proxy_fix import ProxyFix
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=hops, x_proto=hops, x_host=hops)

    # ------------------------------------------------------------------ #
    # Extensions
    # ------------------------------------------------------------------ #
    db.init_app(app)
    migrate.init_app(app, db)
    limiter.init_app(app)
    cors.init_app(
        app,
        resources={r"/api/*": {"origins": app.config.get("CORS_ORIGINS", [])}},
        supports_credentials=True,
    )
    mail.init_app(app)

    # JWT
    jwt.init_app(app)

    @jwt.token_in_blocklist_loader
    def token_blocklist_check(jwt_header, jwt_payload):
        check_jwt_blocklist(jwt_header, jwt_payload)
        return False  # returning False means "not in blocklist"; RevokedTokenError is raised by our check

    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        return jsonify({"error": "Token has expired."}), 401

    @jwt.invalid_token_loader
    def invalid_token_callback(error):
        return jsonify({"error": "Invalid token."}), 401

    @jwt.unauthorized_loader
    def missing_token_callback(error):
        return jsonify({"error": "Authentication required."}), 401

    @jwt.revoked_token_loader
    def revoked_token_callback(jwt_header, jwt_payload):
        return jsonify({"error": "Token has been revoked."}), 401

    # ------------------------------------------------------------------ #
    # Blueprints
    # ------------------------------------------------------------------ #
    from .routes import auth_bp, restaurants_bp, orders_bp, users_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(restaurants_bp)
    app.register_blueprint(orders_bp)
    app.register_blueprint(users_bp)

    from app.cli import register_cli
    register_cli(app)

    # ------------------------------------------------------------------ #
    # Security headers
    # ------------------------------------------------------------------ #
    @app.after_request
    def add_security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = (
            "geolocation=(), microphone=(), camera=()"
        )
        if app.config.get("ENV") == "production":
            response.headers["Strict-Transport-Security"] = (
                "max-age=31536000; includeSubDomains; preload"
            )
        return response

    # ------------------------------------------------------------------ #
    # Global error handlers
    # ------------------------------------------------------------------ #
    @app.errorhandler(400)
    def bad_request(e):
        return jsonify({"error": "Bad request."}), 400

    @app.errorhandler(401)
    def unauthorized(e):
        return jsonify({"error": "Authentication required."}), 401

    @app.errorhandler(403)
    def forbidden(e):
        return jsonify({"error": "Forbidden."}), 403

    @app.errorhandler(404)
    def not_found(e):
        return jsonify({"error": "Resource not found."}), 404

    @app.errorhandler(405)
    def method_not_allowed(e):
        return jsonify({"error": "Method not allowed."}), 405

    @app.errorhandler(429)
    def rate_limited(e):
        return jsonify({"error": "Too many requests. Please slow down."}), 429

    @app.errorhandler(500)
    def internal_error(e):
        logger.error("Internal server error", exc_info=True)
        return jsonify({"error": "An internal error occurred."}), 500

    # ------------------------------------------------------------------ #
    # Health check
    # ------------------------------------------------------------------ #
    @app.get("/healthz")
    def health():
        return jsonify({"status": "ok", "version": "1.0.0"}), 200

    return app
