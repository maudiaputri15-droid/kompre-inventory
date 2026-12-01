"""HTTP helpers shared by the API blueprints."""

from flask import abort, jsonify, request
from werkzeug.exceptions import BadRequest

from app.database.db import get_db
from app.models import ValidationError
from app.services import InventoryService


def get_service() -> InventoryService:
    """Bind the service to the current request's database connection."""
    return InventoryService(get_db())


def parse_json_object() -> dict:
    """Require a JSON media type and a decoded object body."""
    if not request.is_json:
        abort(415)
    try:
        payload = request.get_json(silent=False)
    except BadRequest as error:
        raise ValidationError("Body JSON tidak valid", "body") from error
    if not isinstance(payload, dict):
        raise ValidationError("Body harus berupa objek JSON", "body")
    return payload


def parse_path_id(raw: str) -> int:
    """Convert a path segment to an integer, leaving range checks to the service."""
    try:
        return int(raw)
    except ValueError:
        abort(404)


def success_response(data: object, message: str, status: int = 200):
    """Return the successful API envelope."""
    return jsonify(success=True, message=message, data=data), status


def error_response(
    message: str, errors: dict | None = None, status: int = 400
):
    """Return the failed API envelope."""
    return jsonify(success=False, message=message, errors=errors or {}), status