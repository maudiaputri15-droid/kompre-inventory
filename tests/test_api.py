"""HTTP contract for the inventory REST API."""

import json
import sqlite3
import subprocess
import sys
import textwrap
import time

import pytest


def item_payload(**overrides):
    payload = {
        "name": "Buku",
        "description": "Buku tulis",
        "category": "ATK",
        "price": 5000,
        "stock": 0,
        "minimum_stock": 2,
    }
    payload.update(overrides)
    return payload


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


def create_item(client, **overrides):
    response = client.post("/api/items", json=item_payload(**overrides))
    assert response.status_code == 201, response.get_data(as_text=True)
    return response.get_json()["data"]


def assert_success(response, status, message=None):
    assert response.status_code == status
    assert response.is_json
    body = response.get_json()
    assert set(body) == {"success", "message", "data"}
    assert body["success"] is True
    assert isinstance(body["message"], str)
    if message is not None:
        assert body["message"] == message
    return body["data"]


def assert_error(response, status, field=None):
    assert response.status_code == status
    assert response.is_json
    body = response.get_json()
    assert set(body) == {"success", "message", "errors"}
    assert body["success"] is False
    assert isinstance(body["message"], str)
    assert isinstance(body["errors"], dict)
    if field is not None:
        assert field in body["errors"]
        assert isinstance(body["errors"][field], str)
    return body


# --- items ----------------------------------------------------------------


def test_list_items_empty_uses_success_envelope(client):
    data = assert_success(
        client.get("/api/items"), 200, "Daftar barang berhasil dimuat"
    )
    assert data == []


def test_create_item_with_opening_stock_and_read_detail(client):
    created = assert_success(
        client.post("/api/items", json=item_payload(stock=5)),
        201,
        "Barang berhasil dibuat",
    )
    assert created["id"] > 0
    assert created["stock"] == 5
    assert created["is_low_stock"] is False
    assert created["created_at"].endswith("Z")

    listed = assert_success(
        client.get("/api/items"), 200, "Daftar barang berhasil dimuat"
    )
    assert listed == [created]

    detail = assert_success(
        client.get(f"/api/items/{created['id']}"),
        200,
        "Detail barang berhasil dimuat",
    )
    assert detail == created

    history = assert_success(
        client.get("/api/transactions"), 200, "Riwayat berhasil dimuat"
    )
    assert len(history) == 1
    assert history[0]["transaction_type"] == "IN"
    assert history[0]["quantity"] == 5
    assert history[0]["notes"] == "Stok awal"


def test_create_item_zero_stock_has_no_history_and_defaults(client):
    created = assert_success(
        client.post("/api/items", json={"name": "Pensil", "price": 2500}),
        201,
    )
    assert created["description"] == ""
    assert created["category"] == ""
    assert created["stock"] == 0
    assert created["minimum_stock"] == 0
    assert assert_success(client.get("/api/transactions"), 200) == []


def test_list_items_is_ordered_by_id(client):
    first = create_item(client, name="Buku")
    second = create_item(client, name="Pensil")
    listed = assert_success(client.get("/api/items"), 200)
    assert [item["id"] for item in listed] == [first["id"], second["id"]]


def test_item_crud_round_trip_without_history(client):
    created = create_item(client, stock=0)
    updated = assert_success(
        client.put(f"/api/items/{created['id']}", json=update_payload()),
        200,
        "Barang berhasil diperbarui",
    )
    assert updated["name"] == "Buku A5"
    assert updated["price"] == 6000
    assert updated["minimum_stock"] == 3
    assert updated["stock"] == 0
    assert updated["created_at"] == created["created_at"]

    deleted = assert_success(
        client.delete(f"/api/items/{created['id']}"),
        200,
        "Barang berhasil dihapus",
    )
    assert deleted == {"id": created["id"]}
    assert_error(client.get(f"/api/items/{created['id']}"), 404)


def test_delete_item_with_history_returns_conflict(client):
    created = create_item(client, stock=5)
    body = assert_error(client.delete(f"/api/items/{created['id']}"), 409)
    assert "riwayat" in body["message"]
    detail = assert_success(client.get(f"/api/items/{created['id']}"), 200)
    assert detail["stock"] == 5
    assert len(assert_success(client.get("/api/transactions"), 200)) == 1


@pytest.mark.parametrize(
    ("path", "status", "field"),
    [
        ("/api/items/abc", 404, None),
        ("/api/items/1.5", 404, None),
        ("/api/items/999", 404, None),
        ("/api/items/0", 400, "id"),
        ("/api/items/-1", 400, "id"),
        ("/api/items/9007199254740992", 400, "id"),
    ],
    ids=[
        "text-path",
        "decimal-path",
        "missing",
        "zero",
        "negative",
        "above-max-id",
    ],
)
def test_get_item_path_errors(client, path, status, field):
    assert_error(client.get(path), status, field)


def test_delete_missing_item_is_not_found(client):
    assert_error(client.delete("/api/items/999"), 404)


@pytest.mark.parametrize(
    ("payload", "field"),
    [
        ({"price": 5000}, "name"),
        ({"name": "Buku"}, "price"),
        ({"name": "", "price": 5000}, "name"),
        ({"name": "Buku", "price": -1}, "price"),
        ({"name": "Buku", "price": 1.5}, "price"),
        ({"name": "Buku", "price": "5000"}, "price"),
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
        "text-price",
        "boolean-price",
        "negative-stock",
        "fractional-stock",
        "text-stock",
        "stock-too-large",
        "negative-minimum-stock",
        "unknown-id",
    ],
)
def test_create_item_validation_returns_field_error(client, payload, field):
    assert_error(client.post("/api/items", json=payload), 400, field)
    assert assert_success(client.get("/api/items"), 200) == []


@pytest.mark.parametrize(
    ("payload", "field"),
    [
        (update_payload(stock=0), "stock"),
        (update_payload(warna="merah"), "warna"),
        (update_payload(name=""), "name"),
        (update_payload(price=-1), "price"),
        (update_payload(minimum_stock=-1), "minimum_stock"),
    ],
    ids=["stock-readonly", "unknown-field", "blank-name", "negative-price", "negative-minimum"],
)
def test_update_item_validation_leaves_item_unchanged(client, payload, field):
    created = create_item(client, stock=5)
    assert_error(
        client.put(f"/api/items/{created['id']}", json=payload), 400, field
    )
    detail = assert_success(client.get(f"/api/items/{created['id']}"), 200)
    assert detail["name"] == "Buku"
    assert detail["price"] == 5000
    assert detail["stock"] == 5
    assert len(assert_success(client.get("/api/transactions"), 200)) == 1


def test_update_item_requires_all_metadata(client):
    created = create_item(client, stock=0)
    payload = update_payload()
    del payload["description"]
    assert_error(
        client.put(f"/api/items/{created['id']}", json=payload),
        400,
        "description",
    )


def test_update_missing_item_returns_404_after_valid_payload(client):
    assert_error(
        client.put("/api/items/999", json=update_payload()), 404
    )


def test_update_missing_item_still_validates_payload_first(client):
    assert_error(
        client.put("/api/items/999", json=update_payload(name="")),
        400,
        "name",
    )


# --- transactions ---------------------------------------------------------


def test_stock_in_out_flow_and_history(client):
    created = create_item(client, stock=0)
    stock_in = assert_success(
        client.post(
            "/api/transactions/in",
            json={"item_id": created["id"], "quantity": 5, "notes": "Penerimaan"},
        ),
        201,
        "Stok masuk berhasil dicatat",
    )
    assert stock_in["item"]["stock"] == 5
    assert stock_in["transaction"]["transaction_type"] == "IN"
    assert stock_in["transaction"]["quantity"] == 5
    assert stock_in["transaction"]["item_name"] == "Buku"

    stock_out = assert_success(
        client.post(
            "/api/transactions/out",
            json={"item_id": created["id"], "quantity": 2, "notes": "Pemakaian"},
        ),
        201,
        "Stok keluar berhasil dicatat",
    )
    assert stock_out["item"]["stock"] == 3
    assert stock_out["transaction"]["transaction_type"] == "OUT"

    history = assert_success(client.get("/api/transactions"), 200)
    assert [entry["notes"] for entry in history] == ["Pemakaian", "Penerimaan"]
    assert [entry["transaction_type"] for entry in history] == ["OUT", "IN"]


def test_stock_out_insufficient_returns_400_and_leaves_state(client):
    created = create_item(client, stock=5)
    body = assert_error(
        client.post(
            "/api/transactions/out",
            json={"item_id": created["id"], "quantity": 6},
        ),
        400,
        "quantity",
    )
    assert "Stok tidak mencukupi" in body["errors"]["quantity"]
    assert assert_success(client.get(f"/api/items/{created['id']}"), 200)[
        "stock"
    ] == 5
    assert len(assert_success(client.get("/api/transactions"), 200)) == 1


def test_stock_out_from_empty_stock_is_rejected(client):
    created = create_item(client, stock=0)
    assert_error(
        client.post(
            "/api/transactions/out",
            json={"item_id": created["id"], "quantity": 1},
        ),
        400,
        "quantity",
    )


def test_stock_in_above_maximum_is_rejected(client):
    created = create_item(client, stock=1_000_000)
    assert_error(
        client.post(
            "/api/transactions/in",
            json={"item_id": created["id"], "quantity": 1},
        ),
        400,
        "quantity",
    )
    assert assert_success(client.get(f"/api/items/{created['id']}"), 200)[
        "stock"
    ] == 1_000_000


@pytest.mark.parametrize("path", ["/api/transactions/in", "/api/transactions/out"])
def test_stock_transaction_missing_item_is_not_found(client, path):
    assert_error(
        client.post(path, json={"item_id": 999, "quantity": 1}), 404
    )
    assert assert_success(client.get("/api/transactions"), 200) == []


@pytest.mark.parametrize(
    ("payload", "field"),
    [
        ({"quantity": 1}, "item_id"),
        ({"item_id": 1}, "quantity"),
        ({"item_id": 1, "quantity": 0}, "quantity"),
        ({"item_id": 1, "quantity": -1}, "quantity"),
        ({"item_id": 1, "quantity": 1_000_001}, "quantity"),
        ({"item_id": 1, "quantity": 1.5}, "quantity"),
        ({"item_id": 1, "quantity": "1"}, "quantity"),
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
        "text",
        "boolean",
        "invalid-item-id",
        "null-notes",
        "notes-too-long",
        "unknown-field",
    ],
)
def test_stock_transaction_validation(client, payload, field):
    assert_error(client.post("/api/transactions/in", json=payload), 400, field)
    assert assert_success(client.get("/api/transactions"), 200) == []


def test_stock_payload_is_validated_before_lookup(client):
    assert_error(
        client.post(
            "/api/transactions/in",
            json={"item_id": 999, "quantity": 0},
        ),
        400,
        "quantity",
    )


# --- dashboard ------------------------------------------------------------


def test_dashboard_empty(client):
    data = assert_success(
        client.get("/api/dashboard"), 200, "Dashboard berhasil dimuat"
    )
    assert data == {
        "total_items": 0,
        "total_stock": 0,
        "low_stock_count": 0,
        "low_stock_items": [],
        "recent_transactions": [],
        "inventory_value": "0",
    }


def test_dashboard_summary_and_low_stock(client):
    create_item(client, name="A", price=100, stock=0, minimum_stock=0)
    create_item(client, name="B", price=200, stock=2, minimum_stock=2)
    create_item(client, name="C", price=300, stock=3, minimum_stock=2)
    data = assert_success(client.get("/api/dashboard"), 200)
    assert data["total_items"] == 3
    assert data["total_stock"] == 5
    assert data["low_stock_count"] == 2
    assert [item["name"] for item in data["low_stock_items"]] == ["A", "B"]
    assert data["inventory_value"] == "1300"
    assert len(data["recent_transactions"]) == 2


def test_dashboard_recent_transactions_are_limited_to_five(client):
    created = create_item(client, stock=0)
    for index in range(6):
        assert_success(
            client.post(
                "/api/transactions/in",
                json={
                    "item_id": created["id"],
                    "quantity": 1,
                    "notes": f"in-{index}",
                },
            ),
            201,
        )
    recent = assert_success(client.get("/api/dashboard"), 200)[
        "recent_transactions"
    ]
    assert [entry["notes"] for entry in recent] == [
        "in-5",
        "in-4",
        "in-3",
        "in-2",
        "in-1",
    ]


def test_dashboard_inventory_value_is_exact_string(client):
    create_item(client, name="Mahal", price=1_000_000_000, stock=1_000_000)
    data = assert_success(client.get("/api/dashboard"), 200)
    assert data["inventory_value"] == "1000000000000000"


# --- HTTP envelope and failure modes -------------------------------------


def test_json_media_type_variants(client):
    payload = item_payload(name="Vendor")
    response = client.post(
        "/api/items",
        data=json.dumps(payload),
        content_type="application/vnd.api+json",
    )
    assert response.status_code == 201

    wrong = client.post(
        "/api/items",
        data=json.dumps(item_payload(name="Text")),
        content_type="text/plain",
    )
    assert_error(wrong, 415)

    missing = client.post("/api/items", data=json.dumps(item_payload(name="None")))
    assert_error(missing, 415)


@pytest.mark.parametrize("method", ["post", "put"])
def test_body_endpoints_reject_missing_json_body(client, method):
    path = "/api/items" if method == "post" else "/api/items/1"
    response = getattr(client, method)(path, data="", content_type="application/json")
    assert_error(response, 400, "body")


def test_malformed_json_is_400(client):
    response = client.post(
        "/api/items", data="{bad", content_type="application/json"
    )
    assert_error(response, 400, "body")


@pytest.mark.parametrize("raw", ["null", "[]", '"text"', "1"], ids=["null", "array", "string", "number"])
def test_non_object_json_is_400(client, raw):
    response = client.post(
        "/api/items", data=raw, content_type="application/json"
    )
    assert_error(response, 400, "body")


def test_unknown_route_and_wrong_method_return_json(client):
    unknown = assert_error(client.get("/api/tidak-ada"), 404)
    wrong_method = assert_error(client.post("/api/dashboard"), 405)
    assert "tidak ditemukan" in unknown["message"].lower()
    assert "metode" in wrong_method["message"].lower()


def test_unexpected_exception_is_safe_500(client, app, monkeypatch):
    from app.services import InventoryService

    app.config["PROPAGATE_EXCEPTIONS"] = False

    def explode(self):
        raise RuntimeError("secret detail")

    monkeypatch.setattr(InventoryService, "list_items", explode)
    body = assert_error(client.get("/api/items"), 500)
    assert "secret detail" not in body["message"]
    assert "Traceback" not in json.dumps(body)
    assert "app/services" not in json.dumps(body)


def test_database_lock_returns_503(client, app, monkeypatch):
    from app.services import InventoryService

    app.config["PROPAGATE_EXCEPTIONS"] = False

    def locked(self):
        raise sqlite3.OperationalError("database is locked")

    monkeypatch.setattr(InventoryService, "list_items", locked)
    body = assert_error(client.get("/api/items"), 503)
    assert "sibuk" in body["message"].lower()


def test_real_database_lock_from_another_process_returns_503(
    client, app, tmp_path
):
    """Hold a write lock outside Flask and verify the real timeout path."""
    ready = tmp_path / "lock-ready"
    release = tmp_path / "lock-release"
    script = textwrap.dedent(
        """
        import sqlite3
        import sys
        import time
        from pathlib import Path

        database, ready, release = (Path(value) for value in sys.argv[1:4])
        connection = sqlite3.connect(
            database, timeout=5.0, isolation_level=None
        )
        try:
            connection.execute("BEGIN IMMEDIATE")
            ready.write_text("locked", encoding="utf-8")
            while not release.exists():
                time.sleep(0.01)
        finally:
            connection.close()
        """
    )
    process = subprocess.Popen(
        [
            sys.executable,
            "-c",
            script,
            str(app.config["DATABASE"]),
            str(ready),
            str(release),
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
    )
    helper_rc = None
    helper_stderr = ""
    try:
        deadline = time.monotonic() + 5
        while not ready.exists() and time.monotonic() < deadline:
            if process.poll() is not None:
                break
            time.sleep(0.01)
        helper_error = (
            process.stderr.read() if process.poll() is not None else ""
        )
        assert ready.exists(), f"Lock helper tidak siap: {helper_error}"

        app.config["PROPAGATE_EXCEPTIONS"] = False
        response = client.post(
            "/api/items", json={"name": "Terkunci", "price": 5000}
        )
        body = assert_error(response, 503)
        assert "sibuk" in body["message"].lower()
    finally:
        release.write_text("release", encoding="utf-8")
        try:
            helper_rc = process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            helper_rc = process.wait(timeout=5)
        helper_stderr = process.stderr.read()
        process.stderr.close()

    assert helper_rc == 0, f"Lock helper gagal: {helper_stderr}"
    assert assert_success(client.get("/api/items"), 200) == []
