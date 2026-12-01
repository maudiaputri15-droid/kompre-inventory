"""Domain behavior: item validation, stock invariants and transaction polymorphism."""

import pytest

STAMP = "2026-11-30T08:00:00.000000Z"


def make_barang(**overrides):
    from app.models import Barang

    values = {
        "name": "Buku",
        "description": "Buku tulis",
        "category": "ATK",
        "price": 5000,
        "stock": 10,
        "minimum_stock": 2,
        "id": 1,
        "created_at": STAMP,
        "updated_at": STAMP,
    }
    values.update(overrides)
    return Barang(**values)


def test_item_normalizes_name_and_category():
    barang = make_barang(name="  Buku  ", category="  ATK  ")
    assert barang.name == "Buku"
    assert barang.category == "ATK"


def test_item_defaults_optional_fields():
    from app.models import Barang

    barang = Barang(name="Pensil", price=2500)
    assert barang.description == ""
    assert barang.category == ""
    assert barang.stock == 0
    assert barang.minimum_stock == 0
    assert barang.id is None
    assert barang.created_at is None
    assert barang.updated_at is None


@pytest.mark.parametrize(
    ("overrides", "field"),
    [
        ({"name": ""}, "name"),
        ({"name": "   "}, "name"),
        ({"name": "x" * 101}, "name"),
        ({"name": None}, "name"),
        ({"name": 123}, "name"),
        ({"description": "x" * 1001}, "description"),
        ({"description": None}, "description"),
        ({"category": "x" * 51}, "category"),
        ({"category": None}, "category"),
        ({"price": -1}, "price"),
        ({"price": 1_000_000_001}, "price"),
        ({"price": True}, "price"),
        ({"price": 1.5}, "price"),
        ({"price": "5000"}, "price"),
        ({"price": None}, "price"),
        ({"stock": -1}, "stock"),
        ({"stock": 1_000_001}, "stock"),
        ({"stock": True}, "stock"),
        ({"stock": 1.5}, "stock"),
        ({"stock": "10"}, "stock"),
        ({"minimum_stock": -1}, "minimum_stock"),
        ({"minimum_stock": 1_000_001}, "minimum_stock"),
        ({"minimum_stock": False}, "minimum_stock"),
        ({"minimum_stock": 2.5}, "minimum_stock"),
        ({"id": 0}, "id"),
        ({"id": 9_007_199_254_740_992}, "id"),
        ({"id": True}, "id"),
    ],
    ids=[
        "empty-name",
        "blank-name",
        "name-too-long",
        "null-name",
        "non-text-name",
        "description-too-long",
        "null-description",
        "category-too-long",
        "null-category",
        "negative-price",
        "price-too-large",
        "boolean-price",
        "fractional-price",
        "text-price",
        "null-price",
        "negative-stock",
        "stock-too-large",
        "boolean-stock",
        "fractional-stock",
        "text-stock",
        "negative-minimum-stock",
        "minimum-stock-too-large",
        "boolean-minimum-stock",
        "fractional-minimum-stock",
        "zero-id",
        "id-too-large",
        "boolean-id",
    ],
)
def test_item_rejects_invalid_data(overrides, field):
    from app.models import ValidationError

    with pytest.raises(ValidationError) as error:
        make_barang(**overrides)
    assert error.value.field == field


def test_stock_is_read_only_from_outside():
    barang = make_barang()
    with pytest.raises(AttributeError):
        barang.stock = 99
    assert barang.stock == 10


def test_tambah_stok_increases_stock():
    barang = make_barang(stock=10)
    barang.tambah_stok(5)
    assert barang.stock == 15


def test_tambah_stok_allows_exact_maximum():
    barang = make_barang(stock=999_999)
    barang.tambah_stok(1)
    assert barang.stock == 1_000_000


def test_tambah_stok_cannot_exceed_maximum():
    from app.models import ValidationError

    barang = make_barang(stock=1_000_000)
    with pytest.raises(ValidationError) as error:
        barang.tambah_stok(1)
    assert error.value.field == "quantity"
    assert barang.stock == 1_000_000


def test_kurangi_stok_decreases_stock():
    barang = make_barang(stock=10)
    barang.kurangi_stok(3)
    assert barang.stock == 7


def test_kurangi_stok_allows_exact_available_stock():
    barang = make_barang(stock=10)
    barang.kurangi_stok(10)
    assert barang.stock == 0


def test_kurangi_stok_rejects_more_than_available():
    from app.models import InsufficientStockError

    barang = make_barang(stock=10)
    with pytest.raises(InsufficientStockError) as error:
        barang.kurangi_stok(11)
    assert error.value.field == "quantity"
    assert barang.stock == 10


@pytest.mark.parametrize("quantity", [0, -1, 1.5, True, "2", None])
def test_stock_mutation_rejects_invalid_quantity(quantity):
    from app.models import ValidationError

    for method in ("tambah_stok", "kurangi_stok"):
        barang = make_barang(stock=10)
        with pytest.raises(ValidationError) as error:
            getattr(barang, method)(quantity)
        assert error.value.field == "quantity"
        assert barang.stock == 10


@pytest.mark.parametrize(
    ("stock", "minimum_stock", "expected"),
    [(0, 0, True), (1, 2, True), (2, 2, True), (3, 2, False)],
    ids=["zero-equals-zero", "below", "equal", "above"],
)
def test_low_stock_uses_less_than_or_equal(stock, minimum_stock, expected):
    barang = make_barang(stock=stock, minimum_stock=minimum_stock)
    assert barang.is_low_stock() is expected


def test_to_dict_exposes_api_representation_only():
    barang = make_barang(stock=2, minimum_stock=2)
    assert barang.to_dict() == {
        "id": 1,
        "name": "Buku",
        "description": "Buku tulis",
        "category": "ATK",
        "price": 5000,
        "stock": 2,
        "minimum_stock": 2,
        "created_at": STAMP,
        "updated_at": STAMP,
        "is_low_stock": True,
    }
    assert "_stock" not in barang.to_dict()


def test_base_transaction_cannot_process_directly():
    from app.models import Transaksi

    with pytest.raises(NotImplementedError):
        Transaksi(make_barang(), 1).proses()


def test_incoming_transaction_adds_stock():
    from app.models import TransaksiMasuk

    barang = make_barang(stock=10)
    transaksi = TransaksiMasuk(barang, 5, "Penerimaan")
    hasil = transaksi.proses()
    assert hasil is barang
    assert barang.stock == 15
    assert transaksi.quantity == 5
    assert transaksi.notes == "Penerimaan"


def test_outgoing_transaction_subtracts_stock():
    from app.models import TransaksiKeluar

    barang = make_barang(stock=10)
    transaksi = TransaksiKeluar(barang, 3)
    transaksi.proses()
    assert barang.stock == 7


def test_outgoing_transaction_keeps_stock_when_insufficient():
    from app.models import InsufficientStockError, TransaksiKeluar

    barang = make_barang(stock=2)
    with pytest.raises(InsufficientStockError):
        TransaksiKeluar(barang, 3).proses()
    assert barang.stock == 2


@pytest.mark.parametrize("quantity", [0, -1, 1_000_001, 1.5, True, "2", None])
def test_transaction_rejects_invalid_quantity(quantity):
    from app.models import TransaksiMasuk, ValidationError

    barang = make_barang(stock=10)
    with pytest.raises(ValidationError) as error:
        TransaksiMasuk(barang, quantity)
    assert error.value.field == "quantity"
    assert barang.stock == 10


@pytest.mark.parametrize(
    ("notes", "field"),
    [("x" * 1001, "notes"), (None, "notes"), (123, "notes")],
    ids=["too-long", "null", "non-text"],
)
def test_transaction_rejects_invalid_notes(notes, field):
    from app.models import TransaksiMasuk, ValidationError

    with pytest.raises(ValidationError) as error:
        TransaksiMasuk(make_barang(), 1, notes)
    assert error.value.field == field


def test_transactions_run_polymorphically_through_the_base_contract():
    from app.models import TransaksiKeluar, TransaksiMasuk

    barang = make_barang(stock=10)
    transactions = [
        TransaksiMasuk(barang, 5),
        TransaksiKeluar(barang, 3),
        TransaksiKeluar(barang, 2),
    ]
    for transaksi in transactions:
        transaksi.proses()
    assert barang.stock == 10
    assert [transaksi.TRANSACTION_TYPE for transaksi in transactions] == [
        "IN",
        "OUT",
        "OUT",
    ]