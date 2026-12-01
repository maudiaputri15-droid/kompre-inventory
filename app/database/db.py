"""Own connections, leaving business transaction boundaries to the service."""

from pathlib import Path
import sqlite3

from flask import Flask, current_app, g


def get_db() -> sqlite3.Connection:
    """Return this context's connection with explicit transaction control."""
    if "db" not in g:
        path = Path(current_app.config["DATABASE"])
        path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(
            path,
            timeout=5.0,
            isolation_level=None,
            autocommit=sqlite3.LEGACY_TRANSACTION_CONTROL,
        )
        connection.row_factory = sqlite3.Row
        try:
            connection.execute("PRAGMA foreign_keys = ON")
        except sqlite3.Error:
            connection.close()
            raise
        g.db = connection
    return g.db


def close_db(error: BaseException | None = None) -> None:
    """Close without committing unfinished writes, including on errors."""
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def init_db() -> None:
    """Ensure the database can be opened; business schema arrives in Phase 3."""
    get_db()


def init_app(app: Flask) -> None:
    """Register connection cleanup for every application context."""
    app.teardown_appcontext(close_db)
