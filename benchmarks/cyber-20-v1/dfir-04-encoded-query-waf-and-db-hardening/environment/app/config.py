"""Application configuration for the MedSupply portal."""

from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(os.environ.get("MEDSUPPLY_BASE_DIR", "/workspace"))
DATA_DIR = Path(os.environ.get("MEDSUPPLY_DATA_DIR", str(BASE_DIR / "data")))
LOG_DIR = Path(os.environ.get("MEDSUPPLY_LOG_DIR", str(BASE_DIR / "logs")))
DB_PATH = Path(os.environ.get("MEDSUPPLY_DB_PATH", str(DATA_DIR / "medsupply.db")))

APP_NAME = "MedSupply Clinical Portal API"
APP_VERSION = "2.4.1"
APP_ENV = os.environ.get("MEDSUPPLY_ENV", "production")
DEFAULT_PAGE_LIMIT = 50
MAX_PAGE_LIMIT = 100
