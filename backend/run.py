"""
run.py — Development Server Entry Point
----------------------------------------
Only used locally. Never use this in production.
Render.com uses wsgi.py with gunicorn instead.
"""

import os
from app import create_app

app = create_app(os.environ.get("FLASK_ENV", "development"))

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",   # Accept connections from any network interface
        port=int(os.environ.get("PORT", 5000)),
        debug=app.config["DEBUG"],
        use_reloader=True  # Auto-restart on file changes during development
    )
