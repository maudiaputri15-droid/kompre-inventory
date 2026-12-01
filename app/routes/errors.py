"""Consistent JSON envelopes for domain, HTTP and database failures."""

import sqlite3

from flask import Flask
from werkzeug.exceptions import HTTPException

from app.models import InsufficientStockError, ValidationError
from app.routes.common import error_response
from app.services import ConflictError, NotFoundError


def _register_http_handlers(app: Flask) -> None:
    messages = {
        400: "Permintaan tidak valid",
        404: "Endpoint tidak ditemukan",
        405: "Metode tidak didukung",
        415: "Content-Type harus application/json",
    }

    @app.errorhandler(HTTPException)
    def handle_http_error(error: HTTPException):
        code = error.code or 500
        return error_response(
            messages.get(code, "Permintaan tidak dapat diproses"),
            status=code,
        )


def _register_domain_handlers(app: Flask) -> None:
    @app.errorhandler(ValidationError)
    def handle_validation(error: ValidationError):
        field = error.field or "body"
        return error_response(
            "Validasi gagal", {field: error.message}, status=400
        )

    @app.errorhandler(InsufficientStockError)
    def handle_insufficient_stock(error: InsufficientStockError):
        field = error.field or "quantity"
        return error_response(
            "Stok tidak mencukupi", {field: error.message}, status=400
        )

    @app.errorhandler(NotFoundError)
    def handle_not_found(error: NotFoundError):
        return error_response(str(error), status=404)

    @app.errorhandler(ConflictError)
    def handle_conflict(error: ConflictError):
        return error_response(str(error), status=409)


def _register_database_handlers(app: Flask) -> None:
    @app.errorhandler(sqlite3.OperationalError)
    def handle_operational_error(error: sqlite3.OperationalError):
        text = str(error).lower()
        if "locked" in text or "busy" in text:
            app.logger.warning("Database lock timeout: %s", error)
            return error_response(
                "Database sedang sibuk, coba lagi", status=503
            )
        app.logger.error("Database operation failed: %s", error)
        return error_response("Terjadi kesalahan database", status=500)

    @app.errorhandler(sqlite3.Error)
    def handle_database_error(error: sqlite3.Error):
        app.logger.error("Database failure: %s", error)
        return error_response("Terjadi kesalahan database", status=500)


def _register_unexpected_handler(app: Flask) -> None:
    @app.errorhandler(Exception)
    def handle_unexpected_error(error: Exception):
        app.logger.exception("Unhandled application error")
        return error_response("Terjadi kesalahan internal", status=500)


def register_error_handlers(app: Flask) -> None:
    """Register all handlers once, most specific domain handlers first."""
    _register_domain_handlers(app)
    _register_http_handlers(app)
    _register_database_handlers(app)
    _register_unexpected_handler(app)


__all__ = ["register_error_handlers"]