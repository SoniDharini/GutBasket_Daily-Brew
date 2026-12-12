"""Open tickets with latest orders, replies, and older-order warnings."""

from __future__ import annotations

from typing import Any, Optional

import sqlite3

from part_c.services.flag_service import order_flags
from part_c.services.format_utils import enrich_order_for_display, format_datetime
from part_c.services.order_service import orders_for_phone
from part_c.services.reply_service import suggest_reply


def _latest_and_warnings(
    orders: list[dict[str, Any]],
) -> tuple[Optional[dict[str, Any]], list[dict[str, str]], list[str]]:
    if not orders:
        return None, [], []
    latest = orders[0]
    older_shipped_ids = [
        str(o.get("order_id"))
        for o in orders[1:]
        if (o.get("status") or "").lower() == "shipped" and o.get("order_id")
    ]
    warnings: list[dict[str, str]] = []
    if older_shipped_ids:
        listed = ", ".join(older_shipped_ids)
        warnings.append(
            {
                "code": "older_shipped_order",
                "label": "Older shipped order(s) still undelivered",
                "detail": (
                    f"Also still marked shipped: {listed}. "
                    "Confirm which order the customer means before replying."
                ),
                "order_ids": listed,
            }
        )
    return latest, warnings, older_shipped_ids


def list_open_tickets(
    conn: sqlite3.Connection,
    *,
    reference=None,
    page: int = 1,
    per_page: int = 10,
) -> dict[str, Any]:
    rows = conn.execute(
        """
        SELECT * FROM tickets
        WHERE lower(status) = 'open'
        ORDER BY created_at DESC, ticket_id DESC
        """
    ).fetchall()

    results: list[dict[str, Any]] = []
    for row in rows:
        ticket = dict(row)
        orders = orders_for_phone(
            conn, ticket["customer_phone"], reference=reference
        )
        latest, older_warnings, older_ids = _latest_and_warnings(orders)
        if latest:
            latest = enrich_order_for_display(dict(latest))
            latest["flags"] = order_flags(latest, reference=reference)

        suggested = suggest_reply(
            customer_name=ticket["customer_name"],
            message=ticket["message"],
            latest_order=latest,
            older_shipped_order_ids=older_ids,
        )

        flags = list(latest.get("flags", []) if latest else [])
        results.append(
            {
                "ticket_id": ticket["ticket_id"],
                "created_at": ticket["created_at"],
                "created_at_display": format_datetime(ticket["created_at"]),
                "customer_name": ticket["customer_name"],
                "customer_phone": ticket["customer_phone"],
                "channel": ticket["channel"],
                "message": ticket["message"],
                "status": ticket["status"],
                "latest_order": latest,
                "latest_order_status": latest.get("status") if latest else None,
                "suggested_reply": suggested["reply"],
                "reply_intent": suggested["intent"],
                "warnings": older_warnings,
                "flags": flags,
                "has_orders": bool(orders),
            }
        )

    per_page = 20 if per_page >= 20 else 10
    page = max(1, int(page or 1))
    total = len(results)
    start = (page - 1) * per_page
    end = start + per_page
    return {
        "tickets": results[start:end],
        "count": total,
        "page": page,
        "per_page": per_page,
        "total_pages": max(1, (total + per_page - 1) // per_page),
    }
