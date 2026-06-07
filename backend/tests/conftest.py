"""
conftest.py — Pytest Configuration and Fixtures
-------------------------------------------------
Shared fixtures available to all test files.
Uses a separate test database that is created/destroyed per session.
"""

import pytest
from app import create_app
from app.extensions import db as _db


@pytest.fixture(scope="session")
def app():
    """Create test app with testing config."""
    app = create_app("testing")
    return app


@pytest.fixture(scope="session")
def db(app):
    """Create all tables for the test session, drop after."""
    with app.app_context():
        _db.create_all()
        yield _db
        _db.drop_all()


@pytest.fixture(scope="function")
def db_session(db, app):
    """
    Each test gets a clean DB session.
    Rolls back after each test so tests don't affect each other.
    """
    with app.app_context():
        connection = db.engine.connect()
        transaction = connection.begin()
        yield db
        transaction.rollback()
        connection.close()


@pytest.fixture(scope="function")
def client(app):
    """Flask test client."""
    with app.test_client() as client:
        with app.app_context():
            yield client
