"""Warning flags: shipped delay (created_at proxy) and multiple open tickets."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

import sqlite3

from part_c import config
from part_c.services.format_utils import format_datetime


def parse_created_at(value: str) -> datetime:
    return datetime.fromisoformat(value)


def is_shipped_delay(
    status: str,
    created_at: str,
    *,
    reference: Optional[datetime] = None,
    threshold_days: int = config.SHIPPED_DELAY_DAYS,
) -> bool:
    """True when status is shipped and age > threshold_days.

    Exactly threshold_days does NOT flag. Uses created_at as shipment-age proxy
    because the dataset has no shipped_at column.
    """
    if (status or "").lower() != "shipped":
        return False
    ref = reference or config.get_reference_datetime()
    created = parse_created_at(created_at)
    age = ref - created
    return age.total_seconds() > threshold_days * 24 * 3600


def order_flags(
    order: dict[str, Any] | sqlite3.Row,
    *,
    reference: Optional[datetime] = None,
) -> list[dict[str, str]]:
    flags: list[dict[str, str]] = []
    status = order["status"] if not isinstance(order, dict) else order.get("status")
    created = (
        order["created_at"] if not isinstance(order, dict) else order.get("created_at")
    )
    if is_shipped_delay(str(status), str(created), reference=reference):
        ref = reference or config.get_reference_datetime()
        age_days = int((ref - parse_created_at(str(created))).total_seconds() // 86400)
        flags.append(
            {
                "code": "shipped_delay",
                "label": "Potential shipping delay",
                "detail": (
                    f"Order created {age_days} days ago; still marked shipped — "
                    "potential shipping delay."
                ),
            }
        )
    return flags


def customers_with_multiple_open_tickets(
    conn: sqlite3.Connection,
) -> list[dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT customer_phone, customer_name, COUNT(*) AS open_count
        FROM tickets
        WHERE lower(status) = 'open'
        GROUP BY customer_phone, customer_name
        HAVING COUNT(*) >= 2
        ORDER BY open_count DESC, customer_phone
        """
    ).fetchall()
    return [
        {
            "customer_phone": r["customer_phone"],
            "customer_name": r["customer_name"],
            "open_ticket_count": r["open_count"],
            "flag": "multiple_open_tickets",
        }
        for r in rows
    ]


def delayed_shipped_orders(
    conn: sqlite3.Connection,
    *,
    reference: Optional[datetime] = None,
) -> list[dict[str, Any]]:
    from part_c.services.format_utils import enrich_order_for_display

    ref = reference or config.get_reference_datetime()
    rows = conn.execute(
        """
        SELECT * FROM orders
        WHERE lower(status) = 'shipped'
        ORDER BY created_at ASC
        """
    ).fetchall()
    out: list[dict[str, Any]] = []
    for row in rows:
        if is_shipped_delay(row["status"], row["created_at"], reference=ref):
            item = enrich_order_for_display(dict(row))
            item["flags"] = order_flags(row, reference=ref)
            out.append(item)
    return out


def flag_summary(
    conn: sqlite3.Connection,
    *,
    reference: Optional[datetime] = None,
    page: int = 1,
    per_page: int = 10,
) -> dict[str, Any]:
    delayed = delayed_shipped_orders(conn, reference=reference)
    multi = customers_with_multiple_open_tickets(conn)
    per_page = 20 if per_page >= 20 else 10
    page = max(1, int(page or 1))
    start = (page - 1) * per_page
    end = start + per_page
    delayed_page = delayed[start:end]
    multi_page = multi[start:end]
    return {
        "delayed_shipments": delayed_page,
        "multiple_open_ticket_customers": multi_page,
        "counts": {
            "delayed_shipments": len(delayed),
            "multiple_open_ticket_customers": len(multi),
        },
        "page": page,
        "per_page": per_page,
        "delayed_total_pages": max(1, (len(delayed) + per_page - 1) // per_page),
        "multi_total_pages": max(1, (len(multi) + per_page - 1) // per_page),
        "limitation": (
            "Shipment age uses created_at as a proxy; shipped_at is not in the dataset."
        ),
        "reference_datetime": (reference or config.get_reference_datetime()).isoformat(
            timespec="seconds"
        ),
        "reference_datetime_display": format_datetime(
            (reference or config.get_reference_datetime()).isoformat(timespec="seconds")
        ),
    }
