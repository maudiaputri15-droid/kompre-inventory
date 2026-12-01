"""Server-rendered application shell."""

from flask import Blueprint, render_template


bp = Blueprint("pages", __name__)


@bp.get("/")
def index():
    """Serve the single-page inventory interface."""
    return render_template("index.html")