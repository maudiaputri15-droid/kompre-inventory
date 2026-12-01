"""Dashboard summary endpoint."""

from flask import Blueprint

from app.routes.common import get_service, success_response


bp = Blueprint("dashboard", __name__, url_prefix="/api/dashboard")


@bp.get("")
def dashboard():
    """Return totals, low-stock items and recent movements in one snapshot."""
    return success_response(
        get_service().dashboard(), "Dashboard berhasil dimuat"
    )