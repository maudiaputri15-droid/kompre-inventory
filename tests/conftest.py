"""Shared fixtures; every test gets an isolated database file."""

import pytest


@pytest.fixture
def app(tmp_path):
    from app import create_app

    return create_app({"TESTING": True, "DATABASE": tmp_path / "test.db"})