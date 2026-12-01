"""Schema, constraint and foreign-key behavior at the database boundary."""

import sqlite3

import pytest

STAMP = "2026-11-30T08:00:00.000000Z"

ITEM_COLUMNS = {
    "id",
    "name",
    "description",
    "category",
    "price",
    "stock",
    "minimum_stock",
    "created_at",
    "updated_at",
}
TRANSACTION_COLUMNS = {
    "id",
    "item_id",
    "transaction_type",
    "quantity",
    "notes",
    "created_at",
}


def add_item(db, **overrides):
    values = {
        "name": "Buku",
        "description": "Buku tulis",
        "category": "ATK",
        "price": 5000,
        "stock": 10,
        "minimum_stock": 2,
        "created_at": STAMP,
        "updated_at": STAMP,
    }
    values.update(overrides)
    cursor = db.execute(
        """
        INSERT INTO items
            (name, description, category, price, stock, minimum_stock,
             created_at, updated_at)
        VALUES
            (:name, :description, :category, :price, :stock, :minimum_stock,
             :created_at, :updated_at)
        """,
        values,
    )
    return cursor.lastrowid


def add_transaction(db, item_id, **overrides):
    values = {
        "item_id": item_id,
        "transaction_type": "IN",
        "quantity": 1,
        "notes": "",
        "created_at": STAMP,
    }
    values.update(overrides)
    cursor = db.execute(
        """
        INSERT INTO transactions
            (item_id, transaction_type, quantity, notes, created_at)
        VALUES
            (:item_id, :transaction_type, :quantity, :notes, :created_at)
        """,
        values,
    )
    return cursor.lastrowid


def test_schema_creates_expected_tables_columns_and_index(app):
    from app.database.db import get_db

    with app.app_context():
        db = get_db()
        tables = {
            row["name"]
            for row in db.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        assert {"items", "transactions"} <= tables
        assert {
            row["name"] for row in db.execute("PRAGMA table_info(items)")
        } == ITEM_COLUMNS
        assert {
            row["name"] for row in db.execute("PRAGMA table_info(transactions)")
        } == TRANSACTION_COLUMNS
        assert db.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'index' "
            "AND name = 'idx_transactions_item_id'"
        ).fetchone() is not None


def test_valid_item_and_transaction_round_trip(app):
    from app.database.db import get_db

    with app.app_context():
        db = get_db()
        item_id = add_item(db, name="x" * 100, description="", category="")
        transaction_id = add_transaction(
            db, item_id, quantity=1_000_000, notes="y" * 1000
        )
        item = db.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
        transaction = db.execute(
            "SELECT * FROM transactions WHERE id = ?", (transaction_id,)
        ).fetchone()
        assert item["name"] == "x" * 100
        assert item["price"] == 5000
        assert item["description"] == ""
        assert transaction["transaction_type"] == "IN"
        assert transaction["quantity"] == 1_000_000
        assert transaction["item_id"] == item_id


def test_optional_fields_use_documented_defaults(app):
    from app.database.db import get_db

    with app.app_context():
        db = get_db()
        cursor = db.execute(
            "INSERT INTO items (name, price, created_at, updated_at) "
            "VALUES (?, ?, ?, ?)",
            ("Pensil", 2500, STAMP, STAMP),
        )
        item = db.execute(
            "SELECT * FROM items WHERE id = ?", (cursor.lastrowid,)
        ).fetchone()
        assert tuple(item)[2:7] == ("", "", 2500, 0, 0)


@pytest.mark.parametrize(
    "overrides",
    [
        {"name": ""},
        {"name": "   "},
        {"name": "x" * 101},
        {"name": None},
        {"description": "x" * 1001},
        {"description": None},
        {"category": "x" * 51},
        {"category": None},
        {"price": -1},
        {"price": 1_000_000_001},
        {"price": 1.5},
        {"price": None},
        {"stock": -1},
        {"stock": 1_000_001},
        {"stock": 1.5},
        {"minimum_stock": -1},
        {"minimum_stock": 1_000_001},
        {"created_at": None},
        {"updated_at": None},
    ],
    ids=[
        "empty-name",
        "blank-name",
        "name-too-long",
        "null-name",
        "description-too-long",
        "null-description",
        "category-too-long",
        "null-category",
        "negative-price",
        "price-too-large",
        "fractional-price",
        "null-price",
        "negative-stock",
        "stock-too-large",
        "fractional-stock",
        "negative-minimum-stock",
        "minimum-stock-too-large",
        "null-created-at",
        "null-updated-at",
    ],
)
def test_invalid_item_is_rejected_by_database(app, overrides):
    from app.database.db import get_db

    with app.app_context():
        db = get_db()
        with pytest.raises(sqlite3.IntegrityError):
            add_item(db, **overrides)
        assert db.execute("SELECT COUNT(*) FROM items").fetchone()[0] == 0


@pytest.mark.parametrize(
    "overrides",
    [
        {"transaction_type": "ADJUST"},
        {"transaction_type": None},
        {"quantity": 0},
        {"quantity": -1},
        {"quantity": 1_000_001},
        {"quantity": 1.5},
        {"quantity": None},
        {"item_id": None},
        {"notes": "x" * 1001},
        {"notes": None},
        {"created_at": None},
    ],
    ids=[
        "unknown-type",
        "null-type",
        "zero-quantity",
        "negative-quantity",
        "quantity-too-large",
        "fractional-quantity",
        "null-quantity",
        "null-item-id",
        "notes-too-long",
        "null-notes",
        "null-created-at",
    ],
)
def test_invalid_transaction_is_rejected_by_database(app, overrides):
    from app.database.db import get_db

    with app.app_context():
        db = get_db()
        item_id = add_item(db)
        valid = {"item_id": item_id}
        valid.update(overrides)
        with pytest.raises(sqlite3.IntegrityError):
            add_transaction(db, **valid)
        assert db.execute("SELECT COUNT(*) FROM transactions").fetchone()[0] == 0


def test_transaction_requires_existing_item(app):
    from app.database.db import get_db

    with app.app_context():
        db = get_db()
        with pytest.raises(sqlite3.IntegrityError):
            add_transaction(db, 999)


def test_item_with_history_cannot_be_deleted(app):
    from app.database.db import get_db

    with app.app_context():
        db = get_db()
        item_id = add_item(db, stock=0)
        transaction_id = add_transaction(db, item_id)
        with pytest.raises(sqlite3.IntegrityError):
            db.execute("DELETE FROM items WHERE id = ?", (item_id,))
        assert db.execute("SELECT COUNT(*) FROM items").fetchone()[0] == 1
        assert db.execute(
            "SELECT COUNT(*) FROM transactions WHERE id = ?", (transaction_id,)
        ).fetchone()[0] == 1


def test_item_without_history_can_be_deleted(app):
    from app.database.db import get_db

    with app.app_context():
        db = get_db()
        item_id = add_item(db)
        db.execute("DELETE FROM items WHERE id = ?", (item_id,))
        assert db.execute("SELECT COUNT(*) FROM items").fetchone()[0] == 0


def test_reinitialization_keeps_inventory_rows(app):
    from app.database.db import get_db, init_db

    with app.app_context():
        db = get_db()
        item_id = add_item(db)
        init_db()
        init_db()
        assert db.execute(
            "SELECT name FROM items WHERE id = ?", (item_id,)
        ).fetchone()["name"] == "Buku"