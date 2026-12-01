"""Own connections, leaving business transaction boundaries to the service."""

from pathlib import Path
import sqlite3

from flask import Flask, current_app, g


SCHEMA = """
CREATE TABLE IF NOT EXISTS items (
    id INTEGER PRIMARY KEY CHECK (id > 0),
    name TEXT NOT NULL CHECK (length(trim(name)) BETWEEN 1 AND 100),
    description TEXT NOT NULL DEFAULT '' CHECK (length(description) <= 1000),
    category TEXT NOT NULL DEFAULT '' CHECK (length(category) <= 50),
    price INTEGER NOT NULL
        CHECK (typeof(price) = 'integer' AND price BETWEEN 0 AND 1000000000),
    stock INTEGER NOT NULL DEFAULT 0
        CHECK (typeof(stock) = 'integer' AND stock BETWEEN 0 AND 1000000),
    minimum_stock INTEGER NOT NULL DEFAULT 0
        CHECK (typeof(minimum_stock) = 'integer'
               AND minimum_stock BETWEEN 0 AND 1000000),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY CHECK (id > 0),
    item_id INTEGER NOT NULL,
    transaction_type TEXT NOT NULL CHECK (transaction_type IN ('IN', 'OUT')),
    quantity INTEGER NOT NULL
        CHECK (typeof(quantity) = 'integer' AND quantity BETWEEN 1 AND 1000000),
    notes TEXT NOT NULL DEFAULT '' CHECK (length(notes) <= 1000),
    created_at TEXT NOT NULL,
    FOREIGN KEY (item_id) REFERENCES items (id) ON DELETE RESTRICT
);

CREATE INDEX IF NOT EXISTS idx_transactions_item_id
    ON transactions (item_id);
"""


def connect_database(path: str | Path) -> sqlite3.Connection:
    """Open a configured connection so callers can own transaction boundaries."""
    path = Path(path)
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
    return connection


def get_db() -> sqlite3.Connection:
    """Return this context's connection with explicit transaction control."""
    if "db" not in g:
        g.db = connect_database(current_app.config["DATABASE"])
    return g.db


def close_db(error: BaseException | None = None) -> None:
    """Close without committing unfinished writes, including on errors."""
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def init_db() -> None:
    """Create missing tables without dropping or rewriting existing data."""
    get_db().executescript(SCHEMA)


def init_app(app: Flask) -> None:
    """Register connection cleanup for every application context."""
    app.teardown_appcontext(close_db)
