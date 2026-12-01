"""Domain exceptions that routes and services can translate safely."""


class ValidationError(ValueError):
    """An input violates a domain rule; carries the field for API errors."""

    def __init__(self, message: str, field: str | None = None):
        super().__init__(message)
        self.message = message
        self.field = field


class InsufficientStockError(ValidationError):
    """A stock-out requests more units than are available."""