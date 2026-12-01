"""Register API blueprints and JSON error handlers."""

from flask import Flask


def register_routes(app: Flask) -> None:
    """Attach the API surface to the application factory."""
    from app.routes.dashboard import bp as dashboard_bp
    from app.routes.errors import register_error_handlers
    from app.routes.items import bp as items_bp
    from app.routes.transactions import bp as transactions_bp

    app.register_blueprint(items_bp)
    app.register_blueprint(transactions_bp)
    app.register_blueprint(dashboard_bp)
    register_error_handlers(app)


__all__ = ["register_routes"]