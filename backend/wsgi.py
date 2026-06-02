"""
wsgi.py — Production WSGI Entry Point
---------------------------------------
Render.com runs this with gunicorn:
  gunicorn wsgi:app --workers 4 --bind 0.0.0.0:$PORT

Gunicorn is a production-grade WSGI server that:
  - Handles multiple concurrent requests via worker processes
  - Manages worker crashes and restarts automatically
  - Is far more secure and performant than Flask dev server
"""

import os
from app import create_app

# Force production config on Render
app = create_app(os.environ.get("FLASK_ENV", "production"))
