"""Order lookup by phone, order ID, or AWB."""

from __future__ import annotations

from typing import Any, Optional

import sqlite3

from part_c.services.flag_service import order_flags
from part_c.services.format_utils import enrich_order_for_display
from part_c.services.phone_utils import normalize_phone


def _row_to_order(row: sqlite3.Row, *, reference=None) -> dict[str, Any]:
    data = dict(row)
    # Never expose Python None as UI "None"
    for key in ("courier", "awb"):
        if data.get(key) is None:
            data[key] = ""
    data["flags"] = order_flags(data, reference=reference)
    return enrich_order_for_display(data)


def orders_for_phone(
    conn: sqlite3.Connection,
    phone: str,
    *,
    reference=None,
) -> list[dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT * FROM orders
        WHERE customer_phone = ?
        ORDER BY created_at DESC, order_id DESC
        """,
        (phone,),
    ).fetchall()
    return [_row_to_order(r, reference=reference) for r in rows]


def find_phone_by_order_id(conn: sqlite3.Connection, order_id: str) -> Optional[str]:
    row = conn.execute(
        """
        SELECT customer_phone FROM orders
        WHERE order_id = ? COLLATE NOCASE
        LIMIT 1
        """,
        (order_id.strip(),),
    ).fetchone()
    return row["customer_phone"] if row else None


def find_phone_by_awb(conn: sqlite3.Connection, awb: str) -> Optional[str]:
    row = conn.execute(
        """
        SELECT customer_phone FROM orders
        WHERE awb IS NOT NULL AND awb != '' AND awb = ? COLLATE NOCASE
        LIMIT 1
        """,
        (awb.strip(),),
    ).fetchone()
    return row["customer_phone"] if row else None


def search_orders(
    conn: sqlite3.Connection,
    query: str,
    *,
    reference=None,
) -> dict[str, Any]:
    """Search by phone, order ID, or AWB; return all orders for that customer."""
    q = (query or "").strip()
    if not q:
        return {
            "ok": False,
            "error": "Search query is empty.",
            "match_type": None,
            "customer": None,
            "orders": [],
        }

    match_type = None
    phone: Optional[str] = None

    phone_result = normalize_phone(q)
    if phone_result.ok and phone_result.normalized:
        phone = phone_result.normalized
        match_type = "phone"
    else:
        phone = find_phone_by_order_id(conn, q)
        if phone:
            match_type = "order_id"
        else:
            phone = find_phone_by_awb(conn, q)
            if phone:
                match_type = "awb"

    if not phone:
        # Distinguish invalid phone-shaped input vs unknown id
        digits_only = "".join(ch for ch in q if ch.isdigit())
        if len(digits_only) >= 10 and not phone_result.ok:
            return {
                "ok": False,
                "error": phone_result.error or "Invalid phone number.",
                "match_type": None,
                "customer": None,
                "orders": [],
            }
        return {
            "ok": False,
            "error": "No matching customer orders found.",
            "match_type": None,
            "customer": None,
            "orders": [],
        }

    orders = orders_for_phone(conn, phone, reference=reference)
    if not orders:
        return {
            "ok": False,
            "error": "No matching customer orders found.",
            "match_type": match_type,
            "customer": None,
            "orders": [],
        }

    customer = {
        "customer_name": orders[0]["customer_name"],
        "customer_phone": orders[0]["customer_phone"],
    }
    return {
        "ok": True,
        "error": None,
        "match_type": match_type,
        "customer": customer,
        "orders": orders,
    }


def dashboard_counts(conn: sqlite3.Connection, *, reference=None) -> dict[str, int]:
    from part_c.services.flag_service import flag_summary

    total_orders = conn.execute("SELECT COUNT(*) AS c FROM orders").fetchone()["c"]
    open_tickets = conn.execute(
        "SELECT COUNT(*) AS c FROM tickets WHERE lower(status) = 'open'"
    ).fetchone()["c"]
    flags = flag_summary(conn, reference=reference)
    return {
        "total_orders": total_orders,
        "open_tickets": open_tickets,
        "delayed_shipments": flags["counts"]["delayed_shipments"],
        "multiple_open_ticket_customers": flags["counts"][
            "multiple_open_ticket_customers"
        ],
    }
