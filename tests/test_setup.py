"""Integration checks for configuration, connection ownership and startup."""

import os
from pathlib import Path
import sqlite3
import subprocess
import sys

import pytest


@pytest.fixture
def app(tmp_path):
    from app import create_app

    return create_app({"TESTING": True, "DATABASE": tmp_path / "test.db"})


def test_factory_override_precedes_initialization(tmp_path, monkeypatch):
    from app import create_app
    from app.database.db import get_db

    ignored = tmp_path / "must-not-exist" / "default.db"
    monkeypatch.setenv("INVENTORY_DATABASE", str(ignored))
    chosen = tmp_path / "nested" / "chosen.db"
    application = create_app({"TESTING": True, "DATABASE": chosen})
    assert chosen.is_file()
    assert not ignored.parent.exists()
    with application.app_context():
        connection = get_db()
        assert connection.execute("SELECT 1 AS value").fetchone()["value"] == 1
        assert get_db() is connection


def test_environment_database_is_read_for_each_factory(tmp_path, monkeypatch):
    from app import create_app

    for name in ("first.db", "second.db"):
        path = tmp_path / name
        monkeypatch.setenv("INVENTORY_DATABASE", str(path))
        application = create_app()
        assert Path(application.config["DATABASE"]) == path
        assert path.is_file()
        assert application.debug is False


@pytest.mark.parametrize("exception", [False, True])
def test_teardown_closes_connection_even_after_exception(app, exception):
    from app.database.db import get_db

    try:
        with app.app_context():
            connection = get_db()
            if exception:
                raise RuntimeError("test exception")
    except RuntimeError:
        pass
    with pytest.raises(sqlite3.ProgrammingError, match="closed"):
        connection.execute("SELECT 1")


def test_app_instances_have_isolated_databases(tmp_path):
    from app import create_app
    from app.database.db import get_db

    first = create_app({"TESTING": True, "DATABASE": tmp_path / "one.db"})
    second = create_app({"TESTING": True, "DATABASE": tmp_path / "two.db"})
    with first.app_context():
        first_db = get_db()
        first_db.execute("CREATE TABLE marker (value TEXT)")
        first_db.execute("INSERT INTO marker VALUES (?)", ("first",))
        with second.app_context():
            assert get_db() is not first_db
            assert get_db().execute(
                "SELECT name FROM sqlite_master WHERE name = ?", ("marker",)
            ).fetchone() is None
        assert get_db().execute("SELECT value FROM marker").fetchone()[0] == "first"


def test_initialization_preserves_committed_data(app):
    from app.database.db import get_db, init_db

    with app.app_context():
        db = get_db()
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE marker (value INTEGER)")
        db.execute("INSERT INTO marker VALUES (?)", (42,))
        db.commit()
        init_db()
        init_db()
    with app.app_context():
        assert get_db().execute("SELECT value FROM marker").fetchone()[0] == 42


def test_foreign_keys_enforced_on_each_connection(app):
    from app.database.db import get_db

    with app.app_context():
        db = get_db()
        db.execute("CREATE TABLE parent (id INTEGER PRIMARY KEY)")
        db.execute("CREATE TABLE child (parent_id INTEGER REFERENCES parent(id))")
    for _ in range(2):
        with app.app_context():
            db = get_db()
            assert db.execute("PRAGMA foreign_keys").fetchone()[0] == 1
            with pytest.raises(sqlite3.IntegrityError):
                db.execute("INSERT INTO child VALUES (?)", (99,))


def test_teardown_does_not_commit_unfinished_transaction(app):
    from app.database.db import get_db

    with app.app_context():
        db = get_db()
        db.execute("CREATE TABLE marker (value INTEGER)")
        db.execute("BEGIN IMMEDIATE")
        db.execute("INSERT INTO marker VALUES (?)", (42,))
    with app.app_context():
        assert get_db().execute("SELECT COUNT(*) FROM marker").fetchone()[0] == 0


def test_import_run_has_no_database_or_server_side_effects(tmp_path):
    path = tmp_path / "must-not-exist" / "import.db"
    env = dict(os.environ, INVENTORY_DATABASE=str(path))
    result = subprocess.run(
        [sys.executable, "-c", "import run; print('import finished')"],
        cwd=Path(__file__).resolve().parents[1],
        env=env, capture_output=True, text=True, timeout=10,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "import finished"
    assert not path.parent.exists()
