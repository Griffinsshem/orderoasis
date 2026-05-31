"""
extensions.py — Flask Extension Instances
------------------------------------------
All extensions are instantiated HERE without an app object.
This is required by the app factory pattern — if we passed `app`
here, we'd create a circular import and couldn't run tests easily.

The actual .init_app(app) calls happen in create_app() inside __init__.py.
"""

from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_jwt_extended import JWTManager
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_mail import Mail


db = SQLAlchemy()

migrate = Migrate()

jwt = JWTManager()

cors = CORS()

limiter = Limiter(
    key_func=get_remote_address,   
    default_limits=["200 per day", "50 per hour"], 
    storage_uri="memory://",      
)


mail = Mail()
