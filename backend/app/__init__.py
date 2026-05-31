"""
__init__.py — Application Factory
-----------------------------------
The create_app() function is the single entry point that builds
the entire Flask application. This pattern allows us to:
  1. Create multiple app instances (dev, test, prod) without conflicts
  2. Avoid circular imports by initializing extensions after app creation
  3. Run tests with different configs easily
"""

import logging
from flask import Flask, jsonify
from app.config import config
from app.extensions import db, migrate, jwt, cors, limiter, mail
import app.models  # noqa: F401 — registers all models with SQLAlchemy


def create_app(config_name: str = "default") -> Flask:
    app = Flask(__name__)
    app.config.from_object(config[config_name])

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    mail.init_app(app)

    cors.init_app(
        app,
        resources={r"/api/*": {"origins": app.config["ALLOWED_ORIGINS"]}},
        supports_credentials=True,
        methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization", "X-CSRF-TOKEN"],
    )

    limiter.storage_uri = app.config.get("RATELIMIT_STORAGE_URL", "memory://")
    limiter.init_app(app)

    from app.routes.auth import auth_bp
    from app.routes.users import users_bp
    from app.routes.restaurants import restaurants_bp
    from app.routes.menu import menu_bp
    from app.routes.orders import orders_bp

    app.register_blueprint(auth_bp,        url_prefix="/api/auth")
    app.register_blueprint(users_bp,       url_prefix="/api/users")
    app.register_blueprint(restaurants_bp, url_prefix="/api/restaurants")
    app.register_blueprint(menu_bp,        url_prefix="/api/menu")
    app.register_blueprint(orders_bp,      url_prefix="/api/orders")

    @app.after_request
    def set_security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        response.headers.pop("Server", None)
        return response

    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        return jsonify({"error": "token_expired", "message": "Your session has expired. Please log in again."}), 401

    @jwt.invalid_token_loader
    def invalid_token_callback(error):
        return jsonify({"error": "invalid_token", "message": "Token verification failed."}), 401

    @jwt.unauthorized_loader
    def missing_token_callback(error):
        return jsonify({"error": "authorization_required", "message": "Authentication is required to access this resource."}), 401

    @jwt.revoked_token_loader
    def revoked_token_callback(jwt_header, jwt_payload):
        return jsonify({"error": "token_revoked", "message": "This token has been revoked. Please log in again."}), 401

    @app.errorhandler(400)
    def bad_request(error):
        return jsonify({"error": "bad_request", "message": str(error)}), 400

    @app.errorhandler(403)
    def forbidden(error):
        return jsonify({"error": "forbidden", "message": "Access denied."}), 403

    @app.errorhandler(404)
    def not_found(error):
        return jsonify({"error": "not_found", "message": "Resource not found."}), 404

    @app.errorhandler(429)
    def rate_limit_exceeded(error):
        return jsonify({"error": "rate_limit_exceeded", "message": "Too many requests. Please slow down."}), 429

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return jsonify({"error": "internal_server_error", "message": "An unexpected error occurred."}), 500

    @app.route("/api/health")
    def health_check():
        return jsonify({"status": "healthy", "app": "OrderOasis API", "version": "1.0.0"}), 200

    if not app.debug:
        logging.basicConfig(
            level=logging.WARNING,
            format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
        )

    return app
