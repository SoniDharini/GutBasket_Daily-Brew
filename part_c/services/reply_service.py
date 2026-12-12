"""Deterministic suggested replies — natural, empathetic, no LLM."""

from __future__ import annotations

import re
from typing import Any, Optional


_REFUND_RE = re.compile(
    r"\b(refund|money\s*back|return(ed)?\s*(my\s*)?(order|item)?|reimburse)\b",
    re.IGNORECASE,
)
_DELAY_RE = re.compile(
    r"\b(where\s+is|not\s+arrived|hasn'?t\s+arrived|never\s+got|delay|delayed|shipping|track)\b",
    re.IGNORECASE,
)


def detect_intent(message: str) -> str:
    text = message or ""
    if _REFUND_RE.search(text):
        return "refund"
    if _DELAY_RE.search(text):
        return "delivery_delay"
    return "general"


def _clean(value: Any) -> str:
    if value is None:
        return ""
    text = str(value).strip()
    if text.lower() in {"none", "null"}:
        return ""
    return text


def suggest_reply(
    *,
    customer_name: str,
    message: str,
    latest_order: Optional[dict[str, Any]],
    older_shipped_order_ids: Optional[list[str]] = None,
) -> dict[str, Any]:
    intent = detect_intent(message)
    name = _clean(customer_name) or "there"
    older_ids = [oid for oid in (older_shipped_order_ids or []) if oid]

    if not latest_order:
        reply = (
            f"Hi {name}, thank you for writing in. "
            "I wasn’t able to find an order on this number yet. "
            "Could you share your order ID or the phone number used at checkout "
            "so I can look this up for you?"
        )
        return {"intent": intent, "reply": reply, "based_on_order_id": None}

    order_id = _clean(latest_order.get("order_id"))
    status = _clean(latest_order.get("status")).lower()
    courier = _clean(latest_order.get("courier"))
    awb = _clean(latest_order.get("awb"))
    product = _clean(latest_order.get("product"))

    confirm = ""
    if older_ids:
        listed = ", ".join(older_ids)
        confirm = (
            f" I also see older shipment(s) still marked shipped ({listed}). "
            f"Please confirm whether you’re asking about {order_id} or one of those earlier orders."
        )

    if intent == "refund" or status == "returned":
        product_bit = f" for your {product}" if product else ""
        reply = (
            f"Hi {name}, I’m sorry your order didn’t work out{product_bit}. "
            f"Order {order_id} is marked returned in our system. "
            "I can help with the next steps for your refund — "
            "please confirm the payment method used at checkout, "
            "and our team will take it forward from there."
            f"{confirm}"
        )
        return {"intent": "refund", "reply": reply, "based_on_order_id": order_id}

    if status == "packed":
        reply = (
            f"Hi {name}, thanks for reaching out. "
            f"Order {order_id} is packed and awaiting shipment. "
            "Tracking details will appear once it is handed to the courier. "
            "We’ll keep an eye on it for you."
            f"{confirm}"
        )
    elif status == "shipped":
        track = ""
        if courier and awb:
            track = f" It’s with {courier}, tracking number {awb}."
        elif courier:
            track = f" It’s with {courier}."
        elif awb:
            track = f" Tracking number: {awb}."
        else:
            track = " Tracking details aren’t available on the order yet."
        reply = (
            f"Hi {name}, thanks for your patience. "
            f"Order {order_id} is marked shipped.{track} "
            "If you’d like, reply here and we can help check on its progress."
            f"{confirm}"
        )
    elif status == "delivered":
        reply = (
            f"Hi {name}, thanks for contacting us. "
            f"Order {order_id} is marked delivered in our records. "
            "If you haven’t received it, please share the delivery address on file "
            "and we’ll help investigate with the courier."
            f"{confirm}"
        )
    elif status == "returned":
        reply = (
            f"Hi {name}, I’m sorry for the trouble with order {order_id}. "
            "It’s marked returned. Please tell us whether you’d prefer a refund "
            "or a replacement, and we’ll guide you on the next steps."
            f"{confirm}"
        )
    else:
        reply = (
            f"Hi {name}, thanks for contacting Daily Brew about order {order_id}. "
            "Please share a little more detail and we’ll help from here."
            f"{confirm}"
        )

    return {"intent": intent, "reply": reply, "based_on_order_id": order_id}
