"""Item domain object: owns validation and the stock invariant."""

from app.models.exceptions import InsufficientStockError, ValidationError
from app.models.validation import validate_integer, validate_text

MAX_ID = 9_007_199_254_740_991


class Barang:
    """An inventory item whose stock can only change through its methods."""

    MAX_PRICE = 1_000_000_000
    MAX_STOCK = 1_000_000

    def __init__(
        self,
        name: str,
        price: int,
        description: str = "",
        category: str = "",
        stock: int = 0,
        minimum_stock: int = 0,
        id: int | None = None,
        created_at: str | None = None,
        updated_at: str | None = None,
    ):
        self.id = (
            validate_integer(id, "id", "ID", 1, MAX_ID) if id is not None else None
        )
        self.name = validate_text(
            name, "name", "Nama", 100, required=True, trim=True
        )
        self.description = validate_text(
            description, "description", "Deskripsi", 1000
        )
        self.category = validate_text(
            category, "category", "Kategori", 50, trim=True
        )
        self.price = validate_integer(price, "price", "Harga", 0, self.MAX_PRICE)
        self._stock = validate_integer(
            stock, "stock", "Stok", 0, self.MAX_STOCK
        )
        self.minimum_stock = validate_integer(
            minimum_stock, "minimum_stock", "Minimum stok", 0, self.MAX_STOCK
        )
        self.created_at = created_at
        self.updated_at = updated_at

    @property
    def stock(self) -> int:
        """Read-only; mutations must go through stock methods."""
        return self._stock

    def tambah_stok(self, quantity: int) -> None:
        """Add a positive quantity without exceeding the stock ceiling."""
        quantity = validate_integer(
            quantity, "quantity", "Jumlah", 1, self.MAX_STOCK
        )
        if self._stock + quantity > self.MAX_STOCK:
            raise ValidationError(
                f"Stok tidak boleh melebihi {self.MAX_STOCK}", "quantity"
            )
        self._stock += quantity

    def kurangi_stok(self, quantity: int) -> None:
        """Subtract a positive quantity without allowing negative stock."""
        quantity = validate_integer(
            quantity, "quantity", "Jumlah", 1, self.MAX_STOCK
        )
        if quantity > self._stock:
            raise InsufficientStockError(
                f"Stok tidak mencukupi. Tersedia {self._stock}", "quantity"
            )
        self._stock -= quantity

    def is_low_stock(self) -> bool:
        """Stock at or below the minimum is considered low."""
        return self._stock <= self.minimum_stock

    def to_dict(self) -> dict:
        """Return the API representation without exposing private fields."""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "category": self.category,
            "price": self.price,
            "stock": self.stock,
            "minimum_stock": self.minimum_stock,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "is_low_stock": self.is_low_stock(),
        }