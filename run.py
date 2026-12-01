"""Local and container entry point: python run.py."""

import os

from app import create_app


if __name__ == "__main__":
    create_app().run(
        host=os.environ.get("INVENTORY_HOST", "127.0.0.1"),
        port=5000,
        debug=False,
    )
