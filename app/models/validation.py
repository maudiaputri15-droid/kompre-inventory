"""Reusable input rules shared by the domain models."""

from app.models.exceptions import ValidationError


def validate_integer(
    value: object, field: str, label: str, minimum: int, maximum: int
) -> int:
    """Reject booleans, floats, strings and values outside the inclusive range."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError(f"{label} harus berupa bilangan bulat", field)
    if not minimum <= value <= maximum:
        raise ValidationError(
            f"{label} harus antara {minimum} dan {maximum}", field
        )
    return value


def validate_text(
    value: object,
    field: str,
    label: str,
    max_length: int,
    *,
    required: bool = False,
    trim: bool = False,
) -> str:
    """Validate text, optionally trimming and requiring non-empty content."""
    if not isinstance(value, str):
        raise ValidationError(f"{label} harus berupa teks", field)
    cleaned = value.strip() if trim else value
    if required and not cleaned:
        raise ValidationError(f"{label} wajib diisi", field)
    if len(cleaned) > max_length:
        raise ValidationError(f"{label} maksimal {max_length} karakter", field)
    return cleaned