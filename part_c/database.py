"""SQLite connection, schema, indexes, and CSV import for Part C."""

from __future__ import annotations

import csv
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, Optional

from part_c import config

ORDER_COLUMNS = [
    "order_id",
    "created_at",
    "customer_name",
    "customer_phone",
    "product",
    "quantity",
    "total_amount",
    "pincode",
    "status",
    "courier",
    "awb",
]

TICKET_COLUMNS = [
    "ticket_id",
    "created_at",
    "customer_name",
    "customer_phone",
    "channel",
    "message",
    "status",
]

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS orders (
    order_id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    customer_name TEXT NOT NULL,
    customer_phone TEXT NOT NULL,
    product TEXT NOT NULL,
    quantity INTEGER NOT NULL,
    total_amount REAL NOT NULL,
    pincode TEXT NOT NULL,
    status TEXT NOT NULL,
    courier TEXT,
    awb TEXT
);

CREATE TABLE IF NOT EXISTS tickets (
    ticket_id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    customer_name TEXT NOT NULL,
    customer_phone TEXT NOT NULL,
    channel TEXT NOT NULL,
    message TEXT NOT NULL,
    status TEXT NOT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_orders_awb_unique
ON orders(awb) WHERE awb IS NOT NULL AND awb != '';

CREATE INDEX IF NOT EXISTS idx_orders_phone_created
ON orders(customer_phone, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_orders_order_id_nocase
ON orders(order_id COLLATE NOCASE);

CREATE INDEX IF NOT EXISTS idx_orders_awb_nocase
ON orders(awb COLLATE NOCASE);

CREATE INDEX IF NOT EXISTS idx_tickets_phone_status
ON tickets(customer_phone, status);
"""


def connect(db_path: Optional[Path] = None) -> sqlite3.Connection:
    path = Path(db_path) if db_path else config.DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def get_connection(db_path: Optional[Path] = None) -> Iterator[sqlite3.Connection]:
    conn = connect(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA_SQL)


def _empty_to_none(value: str | None) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text if text else None


def validate_orders_csv(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        raise FileNotFoundError(f"Orders CSV not found: {path}")
    with path.open(encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames is None:
            raise ValueError("orders.csv has no header")
        missing = [c for c in ORDER_COLUMNS if c not in reader.fieldnames]
        if missing:
            raise ValueError(f"orders.csv missing columns: {missing}")
        rows = list(reader)
    if not rows:
        raise ValueError("orders.csv is empty")
    ids = [r["order_id"].strip() for r in rows]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate order_id in orders.csv")
    return rows


def validate_tickets_csv(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        raise FileNotFoundError(f"Tickets CSV not found: {path}")
    with path.open(encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames is None:
            raise ValueError("tickets.csv has no header")
        missing = [c for c in TICKET_COLUMNS if c not in reader.fieldnames]
        if missing:
            raise ValueError(f"tickets.csv missing columns: {missing}")
        rows = list(reader)
    if not rows:
        raise ValueError("tickets.csv is empty")
    ids = [r["ticket_id"].strip() for r in rows]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate ticket_id in tickets.csv")
    return rows


def import_csv_data(
    conn: sqlite3.Connection,
    orders_csv: Path,
    tickets_csv: Path,
    *,
    replace: bool = True,
) -> tuple[int, int]:
    """Import CSVs. Idempotent when replace=True (clears then reloads)."""
    orders = validate_orders_csv(orders_csv)
    tickets = validate_tickets_csv(tickets_csv)
    init_schema(conn)
    if replace:
        conn.execute("DELETE FROM tickets")
        conn.execute("DELETE FROM orders")

    order_sql = """
        INSERT INTO orders (
            order_id, created_at, customer_name, customer_phone,
            product, quantity, total_amount, pincode, status, courier, awb
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """
    for row in orders:
        awb = _empty_to_none(row.get("awb"))
        courier = _empty_to_none(row.get("courier"))
        conn.execute(
            order_sql,
            (
                row["order_id"].strip(),
                row["created_at"].strip(),
                row["customer_name"].strip(),
                row["customer_phone"].strip(),
                row["product"].strip(),
                int(row["quantity"]),
                float(row["total_amount"]),
                row["pincode"].strip(),
                row["status"].strip().lower(),
                courier,
                awb,
            ),
        )

    ticket_sql = """
        INSERT INTO tickets (
            ticket_id, created_at, customer_name, customer_phone,
            channel, message, status
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
    """
    for row in tickets:
        conn.execute(
            ticket_sql,
            (
                row["ticket_id"].strip(),
                row["created_at"].strip(),
                row["customer_name"].strip(),
                row["customer_phone"].strip(),
                row["channel"].strip(),
                row["message"].strip(),
                row["status"].strip().lower(),
            ),
        )
    return len(orders), len(tickets)


def seed_database(
    db_path: Optional[Path] = None,
    orders_csv: Optional[Path] = None,
    tickets_csv: Optional[Path] = None,
) -> tuple[int, int]:
    with get_connection(db_path) as conn:
        return import_csv_data(
            conn,
            orders_csv or config.ORDERS_CSV,
            tickets_csv or config.TICKETS_CSV,
            replace=True,
        )


def list_indexes(conn: sqlite3.Connection) -> list[str]:
    rows = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='index' AND sql IS NOT NULL"
    ).fetchall()
    return sorted(r["name"] for r in rows)
