"""Service behavior: persistence, atomicity, history and dashboard."""

import queue
import sqlite3
import threading

import pytest

from app.models import InsufficientStockError, ValidationError


def item_payload(**overrides):
    payload = {
        "name": "Buku",
        "description": "Buku tulis",
        "category": "ATK",
        "price": 5000,
        "stock": 10,
        "minimum_stock": 2,
    }
    payload.update(overrides)
    return payload


def create_item(service, **overrides):
    return service.create_item(item_payload(**overrides))


def update_payload(**overrides):
    payload = {
        "name": "Buku A5",
        "description": "Buku tulis",
        "category": "ATK",
        "price": 6000,
        "minimum_stock": 3,
    }
    payload.update(overrides)
    return payload


def count(db, table):
    return db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


# --- create ---------------------------------------------------------------


def test_create_item_persists_api_shape_without_history(service, db):
    result = service.create_item(item_payload(stock=0))
    assert set(result) == {
        "id",
        "name",
        "description",
        "category",
        "price",
        "stock",
        "minimum_stock",
        "created_at",
        "updated_at",
        "is_low_stock",
    }
    assert result["id"] > 0
    assert result["stock"] == 0
    assert result["created_at"].endswith("Z")
    assert len(result["created_at"]) == 27
    assert count(db, "items") == 1
    assert count(db, "transactions") == 0


def test_create_item_with_opening_stock_records_single_in(service):
    result = create_item(service, stock=5)
    history = service.list_transactions()
    assert result["stock"] == 5
    assert len(history) == 1
    assert history[0]["transaction_type"] == "IN"
    assert history[0]["quantity"] == 5
    assert history[0]["notes"] == "Stok awal"
    assert history[0]["item_name"] == "Buku"


def test_create_item_applies_defaults(service):
    result = service.create_item({"name": "Pensil", "price": 2500})
    assert result["description"] == ""
    assert result["category"] == ""
    assert result["stock"] == 0
    assert result["minimum_stock"] == 0
    assert service.list_transactions() == []


@pytest.mark.parametrize(
    ("payload", "field"),
    [
        ({"price": 5000}, "name"),
        ({"name": "Buku"}, "price"),
        ({"name": "", "price": 5000}, "name"),
        ({"name": "Buku", "price": -1}, "price"),
        ({"name": "Buku", "price": 1.5}, "price"),
        ({"name": "Buku", "price": True}, "price"),
        ({"name": "Buku", "price": 5000, "stock": -1}, "stock"),
        ({"name": "Buku", "price": 5000, "stock": 1.5}, "stock"),
        ({"name": "Buku", "price": 5000, "stock": "5"}, "stock"),
        ({"name": "Buku", "price": 5000, "stock": 1_000_001}, "stock"),
        (
            {"name": "Buku", "price": 5000, "minimum_stock": -1},
            "minimum_stock",
        ),
        ({"name": "Buku", "price": 5000, "id": 1}, "id"),
    ],
    ids=[
        "missing-name",
        "missing-price",
        "blank-name",
        "negative-price",
        "fractional-price",
        "boolean-price",
        "negative-stock",
        "fractional-stock",
        "text-stock",
        "stock-too-large",
        "negative-minimum-stock",
        "unknown-id",
    ],
)
def test_create_item_rejects_invalid_payload(service, db, payload, field):
    with pytest.raises(ValidationError) as error:
        service.create_item(payload)
    assert error.value.field == field
    assert count(db, "items") == 0
    assert count(db, "transactions") == 0


def test_create_item_accepts_maximum_opening_stock(service):
    result = create_item(service, stock=1_000_000)
    assert result["stock"] == 1_000_000
    assert service.list_transactions()[0]["quantity"] == 1_000_000


def test_create_item_rolls_back_when_opening_history_fails(service, db):
    db.execute(
        "CREATE TRIGGER fail_transactions BEFORE INSERT ON transactions "
        "BEGIN SELECT RAISE(ABORT, 'forced failure'); END"
    )
    try:
        with pytest.raises(sqlite3.IntegrityError):
            create_item(service, stock=5)
    finally:
        db.execute("DROP TRIGGER fail_transactions")
    assert count(db, "items") == 0
    assert count(db, "transactions") == 0
    assert create_item(service, stock=5)["stock"] == 5


# --- read -----------------------------------------------------------------


def test_list_items_orders_by_id(service):
    first = create_item(service, name="Buku", stock=0)
    second = create_item(service, name="Pensil", stock=0)
    assert [item["id"] for item in service.list_items()] == [
        first["id"],
        second["id"],
    ]


def test_get_item_returns_detail_and_missing_is_not_found(service):
    created = create_item(service, stock=0)
    assert service.get_item(created["id"]) == created
    from app.services import NotFoundError

    with pytest.raises(NotFoundError):
        service.get_item(999)


@pytest.mark.parametrize("item_id", [0, -1, 1.5, True, "1", None, 9_007_199_254_740_992])
def test_get_item_rejects_invalid_id(service, item_id):
    with pytest.raises(ValidationError) as error:
        service.get_item(item_id)
    assert error.value.field == "id"


# --- update ---------------------------------------------------------------


def test_update_item_changes_metadata_without_touching_stock_or_history(service):
    created = create_item(service, stock=5)
    updated = service.update_item(created["id"], update_payload())
    assert updated["name"] == "Buku A5"
    assert updated["price"] == 6000
    assert updated["minimum_stock"] == 3
    assert updated["stock"] == 5
    assert updated["created_at"] == created["created_at"]
    assert len(service.list_transactions()) == 1


def test_update_item_rejects_stock_field(service, db):
    created = create_item(service, stock=5)
    with pytest.raises(ValidationError) as error:
        service.update_item(created["id"], update_payload(stock=5))
    assert error.value.field == "stock"
    assert service.get_item(created["id"])["name"] == "Buku"


def test_update_item_rejects_unknown_and_missing_fields(service):
    created = create_item(service)
    with pytest.raises(ValidationError) as unknown:
        service.update_item(created["id"], update_payload(warna="merah"))
    assert unknown.value.field == "warna"

    payload = update_payload()
    del payload["description"]
    with pytest.raises(ValidationError) as missing:
        service.update_item(created["id"], payload)
    assert missing.value.field == "description"
    assert service.get_item(created["id"])["name"] == "Buku"


def test_update_item_missing_id_is_not_found(service):
    from app.services import NotFoundError

    with pytest.raises(NotFoundError):
        service.update_item(999, update_payload())


def test_update_item_validates_payload_before_lookup(service):
    with pytest.raises(ValidationError) as error:
        service.update_item(999, update_payload(name=""))
    assert error.value.field == "name"


def test_renamed_item_shows_current_name_in_history(service):
    created = create_item(service, stock=5)
    service.update_item(created["id"], update_payload(name="Buku Baru"))
    assert service.list_transactions()[0]["item_name"] == "Buku Baru"


# --- delete ---------------------------------------------------------------


def test_delete_item_without_history_succeeds(service):
    created = create_item(service, stock=0)
    assert service.delete_item(created["id"]) == {"id": created["id"]}
    from app.services import NotFoundError

    with pytest.raises(NotFoundError):
        service.get_item(created["id"])


def test_delete_item_with_history_is_conflict(service):
    created = create_item(service, stock=5)
    from app.services import ConflictError

    with pytest.raises(ConflictError):
        service.delete_item(created["id"])
    assert service.get_item(created["id"])["stock"] == 5
    assert len(service.list_transactions()) == 1


def test_delete_missing_item_is_not_found(service):
    from app.services import NotFoundError

    with pytest.raises(NotFoundError):
        service.delete_item(999)


# --- stock transactions ---------------------------------------------------


def test_stock_in_updates_stock_and_records_transaction(service):
    created = service.create_item({"name": "Buku", "price": 5000})
    result = service.stock_in(
        {"item_id": created["id"], "quantity": 5, "notes": "Penerimaan"}
    )
    assert result["item"]["stock"] == 5
    assert result["transaction"]["transaction_type"] == "IN"
    assert result["transaction"]["quantity"] == 5
    assert result["transaction"]["item_name"] == "Buku"
    history = service.list_transactions()
    assert len(history) == 1
    assert history[0]["id"] == result["transaction"]["id"]


def test_stock_out_updates_stock_and_records_transaction(service):
    created = create_item(service, stock=5)
    result = service.stock_out({"item_id": created["id"], "quantity": 3})
    assert result["item"]["stock"] == 2
    assert result["transaction"]["transaction_type"] == "OUT"
    assert service.list_transactions()[0]["quantity"] == 3


def test_stock_out_can_empty_stock(service):
    created = create_item(service, stock=5, minimum_stock=2)
    result = service.stock_out({"item_id": created["id"], "quantity": 5})
    assert result["item"]["stock"] == 0
    assert result["item"]["is_low_stock"] is True


def test_stock_out_insufficient_leaves_everything_unchanged(service, db):
    created = create_item(service, stock=5)
    before = db.execute(
        "SELECT stock, updated_at FROM items WHERE id = ?", (created["id"],)
    ).fetchone()
    with pytest.raises(InsufficientStockError):
        service.stock_out({"item_id": created["id"], "quantity": 6})
    after = db.execute(
        "SELECT stock, updated_at FROM items WHERE id = ?", (created["id"],)
    ).fetchone()
    assert tuple(after) == tuple(before)
    assert len(service.list_transactions()) == 1


def test_stock_in_above_maximum_is_rejected(service):
    created = create_item(service, stock=1_000_000)
    with pytest.raises(ValidationError) as error:
        service.stock_in({"item_id": created["id"], "quantity": 1})
    assert error.value.field == "quantity"
    assert service.get_item(created["id"])["stock"] == 1_000_000


def test_stock_transaction_missing_item_is_not_found(service):
    from app.services import NotFoundError

    with pytest.raises(NotFoundError):
        service.stock_in({"item_id": 999, "quantity": 1})


@pytest.mark.parametrize(
    ("payload", "field"),
    [
        ({"quantity": 1}, "item_id"),
        ({"item_id": 1}, "quantity"),
        ({"item_id": 1, "quantity": 0}, "quantity"),
        ({"item_id": 1, "quantity": -1}, "quantity"),
        ({"item_id": 1, "quantity": 1_000_001}, "quantity"),
        ({"item_id": 1, "quantity": 1.5}, "quantity"),
        ({"item_id": 1, "quantity": True}, "quantity"),
        ({"item_id": 1.5, "quantity": 1}, "item_id"),
        ({"item_id": 1, "quantity": 1, "notes": None}, "notes"),
        ({"item_id": 1, "quantity": 1, "notes": "x" * 1001}, "notes"),
        ({"item_id": 1, "quantity": 1, "warna": "merah"}, "warna"),
    ],
    ids=[
        "missing-item-id",
        "missing-quantity",
        "zero",
        "negative",
        "too-large",
        "fractional",
        "boolean",
        "invalid-item-id",
        "null-notes",
        "notes-too-long",
        "unknown-field",
    ],
)
def test_stock_transaction_rejects_invalid_payload(service, db, payload, field):
    with pytest.raises(ValidationError) as error:
        service.stock_in(payload)
    assert error.value.field == field
    assert count(db, "transactions") == 0


def test_stock_payload_is_validated_before_lookup(service):
    with pytest.raises(ValidationError) as error:
        service.stock_in({"item_id": 999, "quantity": 0})
    assert error.value.field == "quantity"


@pytest.mark.parametrize(
    ("method", "quantity"),
    [("stock_in", 2), ("stock_out", 2)],
    ids=["in", "out"],
)
def test_stock_transaction_rolls_back_when_history_insert_fails(
    service, db, method, quantity
):
    created = create_item(service, stock=5)
    before = db.execute(
        "SELECT stock, updated_at FROM items WHERE id = ?", (created["id"],)
    ).fetchone()
    db.execute(
        "CREATE TRIGGER fail_transactions BEFORE INSERT ON transactions "
        "BEGIN SELECT RAISE(ABORT, 'forced failure'); END"
    )
    try:
        with pytest.raises(sqlite3.IntegrityError):
            getattr(service, method)(
                {"item_id": created["id"], "quantity": quantity}
            )
    finally:
        db.execute("DROP TRIGGER fail_transactions")
    after = db.execute(
        "SELECT stock, updated_at FROM items WHERE id = ?", (created["id"],)
    ).fetchone()
    assert tuple(after) == tuple(before)
    assert count(db, "transactions") == 1


# --- history and dashboard ------------------------------------------------


def test_history_is_newest_first(service):
    created = service.create_item({"name": "Buku", "price": 5000})
    service.stock_in({"item_id": created["id"], "quantity": 5, "notes": "satu"})
    service.stock_out({"item_id": created["id"], "quantity": 1, "notes": "dua"})
    history = service.list_transactions()
    assert [entry["notes"] for entry in history] == ["dua", "satu"]


def test_dashboard_empty_database(service):
    assert service.dashboard() == {
        "total_items": 0,
        "total_stock": 0,
        "low_stock_count": 0,
        "low_stock_items": [],
        "recent_transactions": [],
        "inventory_value": "0",
    }


def test_dashboard_counts_low_stock_and_inventory_value(service):
    service.create_item(
        {"name": "A", "price": 100, "stock": 0, "minimum_stock": 0}
    )
    service.create_item(
        {"name": "B", "price": 200, "stock": 2, "minimum_stock": 2}
    )
    service.create_item(
        {"name": "C", "price": 300, "stock": 3, "minimum_stock": 2}
    )
    dashboard = service.dashboard()
    assert dashboard["total_items"] == 3
    assert dashboard["total_stock"] == 5
    assert dashboard["low_stock_count"] == 2
    assert [item["name"] for item in dashboard["low_stock_items"]] == ["A", "B"]
    assert dashboard["inventory_value"] == "1300"


def test_dashboard_returns_five_recent_transactions(service):
    created = service.create_item({"name": "Buku", "price": 5000})
    for index in range(6):
        service.stock_in(
            {"item_id": created["id"], "quantity": 1, "notes": f"in-{index}"}
        )
    recent = service.dashboard()["recent_transactions"]
    assert len(recent) == 5
    assert [entry["notes"] for entry in recent] == [
        "in-5",
        "in-4",
        "in-3",
        "in-2",
        "in-1",
    ]


def test_dashboard_inventory_value_is_exact_integer_string(service):
    service.create_item(
        {
            "name": "Mahal",
            "price": 1_000_000_000,
            "stock": 1_000_000,
        }
    )
    assert service.dashboard()["inventory_value"] == "1000000000000000"


# --- concurrency ----------------------------------------------------------


def test_concurrent_stock_out_never_goes_negative(app, service):
    from app.database.db import connect_database
    from app.services import InventoryService

    created = create_item(service, stock=5)
    path = app.config["DATABASE"]
    barrier = threading.Barrier(2)
    outcomes = queue.Queue()

    def worker():
        connection = connect_database(path)
        try:
            worker_service = InventoryService(connection)
            barrier.wait(timeout=5)
            try:
                worker_service.stock_out(
                    {"item_id": created["id"], "quantity": 4}
                )
                outcomes.put("ok")
            except InsufficientStockError:
                outcomes.put("insufficient")
            except Exception as error:  # pragma: no cover - failure detail
                outcomes.put(f"error:{error!r}")
        finally:
            connection.close()

    threads = [threading.Thread(target=worker) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=10)
    assert all(not thread.is_alive() for thread in threads)
    results = sorted(outcomes.get(timeout=1) for _ in range(2))
    assert results == ["insufficient", "ok"]
    assert service.get_item(created["id"])["stock"] == 1
    history = service.list_transactions()
    assert len(history) == 2
    assert history[0]["transaction_type"] == "OUT"
    assert history[0]["quantity"] == 4