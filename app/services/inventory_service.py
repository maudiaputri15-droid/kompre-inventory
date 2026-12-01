"""Business logic for inventory items, stock movements and reporting."""

from datetime import datetime, timezone
import sqlite3

from app.models import (
    Barang,
    Transaksi,
    TransaksiKeluar,
    TransaksiMasuk,
    ValidationError,
)
from app.models.item import MAX_ID
from app.models.validation import validate_integer, validate_text


class NotFoundError(Exception):
    """Raised when an item does not exist."""


class ConflictError(Exception):
    """Raised when an item cannot be changed because history depends on it."""


def utc_now() -> str:
    """Return a sortable UTC timestamp with microsecond precision."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


FIELD_LABELS = {
    "name": "Nama",
    "description": "Deskripsi",
    "category": "Kategori",
    "price": "Harga",
    "stock": "Stok",
    "minimum_stock": "Minimum stok",
    "item_id": "ID barang",
    "quantity": "Jumlah",
    "notes": "Catatan",
}

ITEM_FIELDS = {
    "name",
    "description",
    "category",
    "price",
    "stock",
    "minimum_stock",
}

UPDATE_FIELDS = {
    "name",
    "description",
    "category",
    "price",
    "minimum_stock",
}

TRANSACTION_FIELDS = {"item_id", "quantity", "notes"}

INSERT_ITEM = """
INSERT INTO items (
    name, description, category, price, stock, minimum_stock,
    created_at, updated_at
) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
"""

INSERT_TRANSACTION = """
INSERT INTO transactions (
    item_id, transaction_type, quantity, notes, created_at
) VALUES (?, ?, ?, ?, ?)
"""

TRANSACTION_SELECT = """
SELECT
    t.id, t.item_id, i.name AS item_name, t.transaction_type,
    t.quantity, t.notes, t.created_at
FROM transactions AS t
JOIN items AS i ON i.id = t.item_id
ORDER BY t.created_at DESC, t.id DESC
"""


class InventoryService:
    """Coordinate models, validation and durable writes for the application."""

    def __init__(self, connection: sqlite3.Connection):
        self.db = connection

    # --- shared helpers ---------------------------------------------------

    @staticmethod
    def _require_object(payload: object) -> dict:
        if not isinstance(payload, dict):
            raise ValidationError("Body harus berupa objek JSON", "body")
        return payload

    @staticmethod
    def _check_fields(
        payload: dict, allowed: set[str], required: tuple[str, ...]
    ) -> None:
        for field in payload:
            if field not in allowed:
                raise ValidationError(
                    f"Field '{field}' tidak dikenal", field
                )
        for field in required:
            if field not in payload:
                raise ValidationError(
                    f"{FIELD_LABELS.get(field, field)} wajib diisi", field
                )

    @staticmethod
    def _row_to_barang(row: sqlite3.Row) -> Barang:
        return Barang(
            id=row["id"],
            name=row["name"],
            description=row["description"],
            category=row["category"],
            price=row["price"],
            stock=row["stock"],
            minimum_stock=row["minimum_stock"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def _find_barang(self, item_id: object) -> Barang:
        item_id = validate_integer(item_id, "id", "ID", 1, MAX_ID)
        row = self.db.execute(
            "SELECT * FROM items WHERE id = ?", (item_id,)
        ).fetchone()
        if row is None:
            raise NotFoundError("Barang tidak ditemukan")
        return self._row_to_barang(row)

    def _insert_transaction(self, transaksi: Transaksi) -> None:
        cursor = self.db.execute(
            INSERT_TRANSACTION,
            (
                transaksi.barang.id,
                transaksi.TRANSACTION_TYPE,
                transaksi.quantity,
                transaksi.notes,
                transaksi.created_at,
            ),
        )
        transaksi.id = cursor.lastrowid

    @staticmethod
    def _transaction_response(
        transaksi: Transaksi, item_name: str
    ) -> dict:
        return {
            "id": transaksi.id,
            "item_id": transaksi.barang.id,
            "item_name": item_name,
            "transaction_type": transaksi.TRANSACTION_TYPE,
            "quantity": transaksi.quantity,
            "notes": transaksi.notes,
            "created_at": transaksi.created_at,
        }

    @staticmethod
    def _transaction_row(row: sqlite3.Row) -> dict:
        return {
            "id": row["id"],
            "item_id": row["item_id"],
            "item_name": row["item_name"],
            "transaction_type": row["transaction_type"],
            "quantity": row["quantity"],
            "notes": row["notes"],
            "created_at": row["created_at"],
        }

    # --- item reads -------------------------------------------------------

    def list_items(self) -> list[dict]:
        """Return every item ordered by id."""
        rows = self.db.execute("SELECT * FROM items ORDER BY id").fetchall()
        return [self._row_to_barang(row).to_dict() for row in rows]

    def get_item(self, item_id: object) -> dict:
        """Return one item or raise NotFoundError."""
        return self._find_barang(item_id).to_dict()

    # --- item writes ------------------------------------------------------

    def create_item(self, payload: object) -> dict:
        """Create an item and an opening IN record when initial stock is positive."""
        payload = self._require_object(payload)
        self._check_fields(payload, ITEM_FIELDS, ("name", "price"))

        initial_stock = validate_integer(
            payload.get("stock", 0), "stock", "Stok", 0, Barang.MAX_STOCK
        )
        barang = Barang(
            name=payload["name"],
            price=payload["price"],
            description=payload.get("description", ""),
            category=payload.get("category", ""),
            stock=0,
            minimum_stock=payload.get("minimum_stock", 0),
        )
        now = utc_now()
        barang.created_at = now
        barang.updated_at = now

        opening = None
        if initial_stock > 0:
            opening = TransaksiMasuk(barang, initial_stock, "Stok awal")
            opening.created_at = now
            opening.proses()

        self.db.execute("BEGIN IMMEDIATE")
        try:
            cursor = self.db.execute(
                INSERT_ITEM,
                (
                    barang.name,
                    barang.description,
                    barang.category,
                    barang.price,
                    barang.stock,
                    barang.minimum_stock,
                    barang.created_at,
                    barang.updated_at,
                ),
            )
            barang.id = cursor.lastrowid
            if opening is not None:
                self._insert_transaction(opening)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return barang.to_dict()

    def update_item(self, item_id: object, payload: object) -> dict:
        """Replace item metadata; stock is intentionally not editable here."""
        payload = self._require_object(payload)
        if "stock" in payload:
            raise ValidationError(
                "Stok hanya dapat diubah melalui transaksi", "stock"
            )
        self._check_fields(payload, UPDATE_FIELDS, (
            "name",
            "price",
            "description",
            "category",
            "minimum_stock",
        ))

        validated = Barang(
            name=payload["name"],
            price=payload["price"],
            description=payload["description"],
            category=payload["category"],
            stock=0,
            minimum_stock=payload["minimum_stock"],
        )

        self.db.execute("BEGIN IMMEDIATE")
        try:
            barang = self._find_barang(item_id)
            barang.name = validated.name
            barang.description = validated.description
            barang.category = validated.category
            barang.price = validated.price
            barang.minimum_stock = validated.minimum_stock
            barang.updated_at = utc_now()
            self.db.execute(
                """
                UPDATE items
                SET name = ?, description = ?, category = ?, price = ?,
                    minimum_stock = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    barang.name,
                    barang.description,
                    barang.category,
                    barang.price,
                    barang.minimum_stock,
                    barang.updated_at,
                    barang.id,
                ),
            )
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return barang.to_dict()

    def delete_item(self, item_id: object) -> dict:
        """Delete an item only when no transaction history references it."""
        item_id = validate_integer(item_id, "id", "ID", 1, MAX_ID)

        self.db.execute("BEGIN IMMEDIATE")
        try:
            self._find_barang(item_id)
            history_count = self.db.execute(
                "SELECT COUNT(*) FROM transactions WHERE item_id = ?",
                (item_id,),
            ).fetchone()[0]
            if history_count:
                raise ConflictError(
                    "Barang memiliki riwayat transaksi dan tidak dapat dihapus"
                )
            self.db.execute("DELETE FROM items WHERE id = ?", (item_id,))
            self.db.commit()
        except sqlite3.IntegrityError as error:
            self.db.rollback()
            raise ConflictError(
                "Barang memiliki riwayat transaksi dan tidak dapat dihapus"
            ) from error
        except Exception:
            self.db.rollback()
            raise
        return {"id": item_id}

    # --- stock movements --------------------------------------------------

    def stock_in(self, payload: object) -> dict:
        """Record incoming stock through the polymorphic transaction model."""
        return self._record_transaction(payload, TransaksiMasuk)

    def stock_out(self, payload: object) -> dict:
        """Record outgoing stock through the polymorphic transaction model."""
        return self._record_transaction(payload, TransaksiKeluar)

    def _record_transaction(
        self, payload: object, transaction_class: type[Transaksi]
    ) -> dict:
        payload = self._require_object(payload)
        self._check_fields(
            payload, TRANSACTION_FIELDS, ("item_id", "quantity")
        )
        item_id = validate_integer(
            payload["item_id"], "item_id", "ID barang", 1, MAX_ID
        )
        quantity = validate_integer(
            payload["quantity"], "quantity", "Jumlah", 1, Barang.MAX_STOCK
        )
        notes = validate_text(
            payload.get("notes", ""), "notes", "Catatan", 1000
        )

        self.db.execute("BEGIN IMMEDIATE")
        try:
            barang = self._find_barang(item_id)
            transaksi = transaction_class(barang, quantity, notes)
            transaksi.created_at = utc_now()
            transaksi.proses()
            barang.updated_at = transaksi.created_at
            self.db.execute(
                "UPDATE items SET stock = ?, updated_at = ? WHERE id = ?",
                (barang.stock, barang.updated_at, barang.id),
            )
            self._insert_transaction(transaksi)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        return {
            "transaction": self._transaction_response(transaksi, barang.name),
            "item": barang.to_dict(),
        }

    # --- history and dashboard -------------------------------------------

    def list_transactions(self) -> list[dict]:
        """Return all movements, newest first, with the item's current name."""
        rows = self.db.execute(TRANSACTION_SELECT).fetchall()
        return [self._transaction_row(row) for row in rows]

    def dashboard(self) -> dict:
        """Return a consistent summary snapshot for the dashboard."""
        self.db.execute("BEGIN")
        try:
            rows = self.db.execute("SELECT * FROM items ORDER BY id").fetchall()
            items = [self._row_to_barang(row) for row in rows]
            recent_rows = self.db.execute(
                TRANSACTION_SELECT + " LIMIT 5"
            ).fetchall()
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        low_stock_items = [
            item.to_dict() for item in items if item.is_low_stock()
        ]
        inventory_value = 0
        for item in items:
            inventory_value += item.price * item.stock

        return {
            "total_items": len(items),
            "total_stock": sum(item.stock for item in items),
            "low_stock_count": len(low_stock_items),
            "low_stock_items": low_stock_items,
            "recent_transactions": [
                self._transaction_row(row) for row in recent_rows
            ],
            "inventory_value": str(inventory_value),
        }


__all__ = [
    "ConflictError",
    "InventoryService",
    "NotFoundError",
    "utc_now",
]