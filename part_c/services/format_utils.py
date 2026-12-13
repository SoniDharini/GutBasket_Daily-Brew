"""Display formatting — does not change stored database values."""

from __future__ import annotations

from datetime import datetime
from typing import Any


def format_datetime(value: str | None) -> str:
    """Human-readable date like '25 Nov 2026, 9:05 AM' (no leading zero on hour)."""
    if not value:
        return "—"
    text = str(value).strip()
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        return text.replace("T", " ")
    day = str(dt.day)  # no leading zero: 4 Dec 2026
    hour = dt.strftime("%I").lstrip("0") or "0"
    return f"{day} {dt.strftime('%b %Y')}, {hour}:{dt.strftime('%M %p')}"


def format_inr(value: Any) -> str:
    if value is None or value == "":
        return "—"
    try:
        amount = float(value)
    except (TypeError, ValueError):
        return str(value)
    if amount == int(amount):
        return f"₹{int(amount)}"
    return f"₹{amount:,.2f}"


def format_status(value: Any) -> str:
    text = str(value or "").strip()
    if not text:
        return "—"
    return text[:1].upper() + text[1:].lower()


def format_channel(value: Any) -> str:
    return format_status(value)


def format_count(value: Any) -> str:
    try:
        return f"{int(value):,}"
    except (TypeError, ValueError):
        return str(value) if value is not None else "—"


def enrich_order_for_display(order: dict[str, Any]) -> dict[str, Any]:
    out = dict(order)
    out["created_at_display"] = format_datetime(order.get("created_at"))
    out["total_amount_display"] = format_inr(order.get("total_amount"))
    out["status_display"] = format_status(order.get("status"))
    for key in ("courier", "awb"):
        if out.get(key) in (None, ""):
            out[key] = ""
            out[f"{key}_display"] = "—"
        else:
            out[f"{key}_display"] = out[key]
    return out
