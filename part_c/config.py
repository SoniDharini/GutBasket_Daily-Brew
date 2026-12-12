"""Part C configuration — paths, database, delay threshold, reference date."""

from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

PART_C_DIR = Path(__file__).resolve().parent
REPO_ROOT = PART_C_DIR.parent
DATA_DIR = PART_C_DIR / "data"
ORDERS_CSV = DATA_DIR / "orders.csv"
TICKETS_CSV = DATA_DIR / "tickets.csv"
DB_PATH = PART_C_DIR / "daily_brew.db"

# Shipped-delay flag: age measured from created_at (proxy for shipped_at — documented).
SHIPPED_DELAY_DAYS = 7  # exactly 7 days must NOT flag; more than 7 must flag

# Default reference aligned with sample order timeline (override via env).
DEFAULT_REFERENCE_DATETIME = "2026-12-04T12:00:00"
_REF = os.getenv("PART_C_REFERENCE_DATETIME", DEFAULT_REFERENCE_DATETIME).strip()


def get_reference_datetime() -> datetime:
    if _REF:
        return datetime.fromisoformat(_REF)
    return datetime.now()
