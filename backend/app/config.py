import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()


class Config:
    """
    Base configuration — shared by ALL environments.
    Never instantiated directly; subclasses inherit from it.
    """

    SECRET_KEY = os.environ.get("SECRET_KEY")
    if not SECRET_KEY:
        raise ValueError("No SECRET_KEY set in environment variables")

    DEBUG = False
    TESTING = False

    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL")
    if not SQLALCHEMY_DATABASE_URI:
        raise ValueError("No DATABASE_URL set in environment variables")

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,      
        "pool_recycle": 300,        
        "pool_size": 10,            
        "max_overflow": 20,          
    }

    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY")
    if not JWT_SECRET_KEY:
        raise ValueError("No JWT_SECRET_KEY set in environment variables")

    JWT_ACCESS_TOKEN_EXPIRES = timedelta(
        seconds=int(os.environ.get("JWT_ACCESS_TOKEN_EXPIRES", 900))
    )

    JWT_REFRESH_TOKEN_EXPIRES = timedelta(
        seconds=int(os.environ.get("JWT_REFRESH_TOKEN_EXPIRES", 604800))
    )

    JWT_TOKEN_LOCATION = ["headers", "cookies"]

    JWT_COOKIE_SECURE = True          
    JWT_COOKIE_CSRF_PROTECT = True    
    JWT_COOKIE_SAMESITE = "Strict"    

    ALLOWED_ORIGINS = os.environ.get("ALLOWED_ORIGINS", "http://localhost:3000").split(",")

    RATELIMIT_STORAGE_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
    RATELIMIT_DEFAULT = "200 per day;50 per hour" 

    MAIL_SERVER = os.environ.get("MAIL_SERVER", "smtp.gmail.com")
    MAIL_PORT = int(os.environ.get("MAIL_PORT", 587))
    MAIL_USE_TLS = True          
    MAIL_USE_SSL = False
    MAIL_USERNAME = os.environ.get("MAIL_USERNAME")
    MAIL_PASSWORD = os.environ.get("MAIL_PASSWORD")
    MAIL_DEFAULT_SENDER = os.environ.get("MAIL_DEFAULT_SENDER", "noreply@orderoasis.com")

    TOTP_ISSUER = os.environ.get("TOTP_ISSUER", "OrderOasis")

    SESSION_COOKIE_SECURE = True      
    SESSION_COOKIE_HTTPONLY = True   
    SESSION_COOKIE_SAMESITE = "Strict"


class DevelopmentConfig(Config):
    """
    Development environment — relaxed security for local work.
    Overrides only what needs to change from the base Config.
    """
    DEBUG = True

    JWT_COOKIE_SECURE = False
    SESSION_COOKIE_SECURE = False

    SQLALCHEMY_ECHO = True


class TestingConfig(Config):
    """
    Testing environment — uses a separate in-memory DB, disables CSRF.
    """
    TESTING = True
    DEBUG = True

    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "TEST_DATABASE_URL",
        "postgresql://user:password@localhost:5432/orderoasis_test"
    )

    JWT_COOKIE_CSRF_PROTECT = False
    WTF_CSRF_ENABLED = False

    BCRYPT_LOG_ROUNDS = 4


class ProductionConfig(Config):
    """
    Production environment — maximum security, no debug, strict settings.
    Inherits everything from Config; only adds production-specific items.
    """
    DEBUG = False
    TESTING = False

    PREFERRED_URL_SCHEME = "https"

    RATELIMIT_DEFAULT = "100 per day;20 per hour"


config = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig,
}
