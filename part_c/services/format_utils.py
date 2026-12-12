"""Display formatting — does not change stored database values."""

from __future__ import annotations

from datetime import datetime
from typing import Any


def format_datetime(value: str | None) -> str:
    if not value:
        return "—"
    text = str(value).strip()
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        return text.replace("T", " ")
    return dt.strftime("%d %b %Y, %I:%M %p")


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


def enrich_order_for_display(order: dict[str, Any]) -> dict[str, Any]:
    out = dict(order)
    out["created_at_display"] = format_datetime(order.get("created_at"))
    out["total_amount_display"] = format_inr(order.get("total_amount"))
    for key in ("courier", "awb"):
        if out.get(key) in (None, ""):
            out[key] = ""
            out[f"{key}_display"] = "—"
        else:
            out[f"{key}_display"] = out[key]
    return out
