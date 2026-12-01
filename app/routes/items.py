"""Item CRUD endpoints."""

from flask import Blueprint

from app.routes.common import (
    get_service,
    parse_json_object,
    parse_path_id,
    success_response,
)


bp = Blueprint("items", __name__, url_prefix="/api/items")


@bp.get("")
def list_items():
    """Return every item ordered by id."""
    return success_response(
        get_service().list_items(), "Daftar barang berhasil dimuat"
    )


@bp.post("")
def create_item():
    """Create an item, recording opening stock as an IN transaction."""
    payload = parse_json_object()
    return success_response(
        get_service().create_item(payload),
        "Barang berhasil dibuat",
        201,
    )


@bp.get("/<item_id>")
def get_item(item_id: str):
    """Return one item by id."""
    return success_response(
        get_service().get_item(parse_path_id(item_id)),
        "Detail barang berhasil dimuat",
    )


@bp.put("/<item_id>")
def update_item(item_id: str):
    """Replace metadata without changing stock or history."""
    payload = parse_json_object()
    return success_response(
        get_service().update_item(parse_path_id(item_id), payload),
        "Barang berhasil diperbarui",
    )


@bp.delete("/<item_id>")
def delete_item(item_id: str):
    """Delete an item only when it has no transaction history."""
    return success_response(
        get_service().delete_item(parse_path_id(item_id)),
        "Barang berhasil dihapus",
    )