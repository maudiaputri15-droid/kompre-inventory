"""Default paths independent of the shell's working directory."""

from pathlib import Path


class Config:
    DATABASE = Path(__file__).resolve().parents[1] / "data" / "inventory.db"
    DEBUG = False
