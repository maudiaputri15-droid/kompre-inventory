"""Flask application factory."""

import os

from flask import Flask

from app.config import Config
from app.database import db
from app.routes import register_routes


def create_app(test_config: dict | None = None) -> Flask:
    """Apply configuration before opening any database connection."""
    app = Flask(__name__)
    app.config.from_object(Config)
    app.config["DATABASE"] = os.environ.get("INVENTORY_DATABASE", Config.DATABASE)
    if test_config is not None:
        app.config.update(test_config)

    db.init_app(app)
    register_routes(app)
    with app.app_context():
        db.init_db()
    return app
