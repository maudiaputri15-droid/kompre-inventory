"""Transaction hierarchy: one interface, different stock effects."""

from app.models.exceptions import ValidationError
from app.models.item import Barang
from app.models.validation import validate_integer, validate_text


class Transaksi:
    """Base transaction contract; subclasses decide the stock direction."""

    TRANSACTION_TYPE: str | None = None

    def __init__(self, barang: Barang, quantity: int, notes: str = ""):
        if not isinstance(barang, Barang):
            raise ValidationError("Barang harus berupa objek Barang", "item_id")
        self.barang = barang
        self.quantity = validate_integer(
            quantity, "quantity", "Jumlah", 1, Barang.MAX_STOCK
        )
        self.notes = validate_text(notes, "notes", "Catatan", 1000)
        self.id = None
        self.created_at = None

    def proses(self) -> Barang:
        """Apply the transaction to the item and return the updated item."""
        raise NotImplementedError(
            "Subclass Transaksi harus mengimplementasikan proses()"
        )


class TransaksiMasuk(Transaksi):
    """Incoming stock: increases the item's stock."""

    TRANSACTION_TYPE = "IN"

    def proses(self) -> Barang:
        self.barang.tambah_stok(self.quantity)
        return self.barang


class TransaksiKeluar(Transaksi):
    """Outgoing stock: decreases the item's stock."""

    TRANSACTION_TYPE = "OUT"

    def proses(self) -> Barang:
        self.barang.kurangi_stok(self.quantity)
        return self.barang