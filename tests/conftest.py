"""Shared fixtures; every test gets an isolated database file."""

import pytest


@pytest.fixture
def app(tmp_path):
    from app import create_app

    return create_app({"TESTING": True, "DATABASE": tmp_path / "test.db"})


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def db(app):
    from app.database.db import get_db

    with app.app_context():
        yield get_db()


@pytest.fixture
def service(db):
    from app.services import InventoryService

    return InventoryService(db)
