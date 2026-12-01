"""Stock-in, stock-out and history endpoints."""

from flask import Blueprint

from app.routes.common import (
    get_service,
    parse_json_object,
    success_response,
)


bp = Blueprint("transactions", __name__, url_prefix="/api/transactions")


@bp.post("/in")
def stock_in():
    """Record incoming stock."""
    payload = parse_json_object()
    return success_response(
        get_service().stock_in(payload),
        "Stok masuk berhasil dicatat",
        201,
    )


@bp.post("/out")
def stock_out():
    """Record outgoing stock."""
    payload = parse_json_object()
    return success_response(
        get_service().stock_out(payload),
        "Stok keluar berhasil dicatat",
        201,
    )


@bp.get("")
def list_transactions():
    """Return transaction history, newest first."""
    return success_response(
        get_service().list_transactions(), "Riwayat berhasil dimuat"
    )