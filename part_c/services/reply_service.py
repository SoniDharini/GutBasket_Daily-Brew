"""Deterministic suggested replies — natural, empathetic, no LLM.

Status always comes from the order record. Intent comes from the customer
message. Templates combine both; refund intent never invents a "returned" status.
"""

from __future__ import annotations

import re
from typing import Any, Optional


_REFUND_RE = re.compile(
    r"\b(refund|money\s*back|reimburse|want\s+(a\s+)?refund)\b",
    re.IGNORECASE,
)
_DAMAGED_RE = re.compile(
    r"\b(damaged|broken|leak(ed|ing)?|cracked|smashed)\b",
    re.IGNORECASE,
)
_DELAY_RE = re.compile(
    r"\b(where\s+is|not\s+arrived|hasn'?t\s+arrived|never\s+got|"
    r"delay|delayed|shipping|track|update\s+on\s+my\s+order|"
    r"status\s+of\s+my\s+order)\b",
    re.IGNORECASE,
)


def detect_intent(message: str) -> str:
    """Classify complaint intent from the customer message only."""
    text = message or ""
    wants_refund = bool(_REFUND_RE.search(text))
    reports_damage = bool(_DAMAGED_RE.search(text))
    if wants_refund and reports_damage:
        return "refund_damaged"
    if wants_refund:
        return "refund"
    if reports_damage:
        return "damaged"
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


def _is_refundish(intent: str) -> bool:
    return intent in {"refund", "refund_damaged", "damaged"}


def _tracking_bit(courier: str, awb: str) -> str:
    if courier and awb:
        return f" It’s with {courier}, tracking number {awb}."
    if courier:
        return f" It’s with {courier}."
    if awb:
        return f" Tracking number: {awb}."
    return " Tracking details aren’t available on the order yet."


def _status_update_reply(
    *,
    name: str,
    order_id: str,
    status: str,
    courier: str,
    awb: str,
    confirm: str,
) -> str:
    if status == "packed":
        return (
            f"Hi {name}, thanks for reaching out. "
            f"Order {order_id} is packed and awaiting shipment. "
            "Tracking details will appear once it is handed to the courier. "
            f"We’ll keep an eye on it for you.{confirm}"
        )
    if status == "shipped":
        return (
            f"Hi {name}, thanks for your patience. "
            f"Order {order_id} is marked shipped.{_tracking_bit(courier, awb)} "
            f"If you’d like, reply here and we can help check on its progress.{confirm}"
        )
    if status == "delivered":
        return (
            f"Hi {name}, thanks for contacting us. "
            f"Order {order_id} is marked delivered in our records. "
            "If you haven’t received it, please share the delivery address on file "
            f"and we’ll help investigate with the courier.{confirm}"
        )
    if status == "returned":
        return (
            f"Hi {name}, thanks for writing in. "
            f"Order {order_id} is marked returned in our system. "
            "Please tell us what assistance you need next — for example a refund "
            f"review or another question about this order — and we’ll help from there.{confirm}"
        )
    return (
        f"Hi {name}, thanks for contacting Daily Brew about order {order_id}. "
        f"Please share a little more detail and we’ll help from here.{confirm}"
    )


def _refund_reply(
    *,
    name: str,
    order_id: str,
    status: str,
    intent: str,
    confirm: str,
) -> str:
    damaged = intent in {"damaged", "refund_damaged"}
    damage_ack = (
        " I’m sorry to hear something arrived damaged — "
        "please share what was affected and a photo if you have one, "
        "without assuming which item until you confirm. "
        if damaged
        else " "
    )

    if status == "delivered":
        return (
            f"Hi {name}, thank you for reaching out.{damage_ack}"
            f"Order {order_id} is marked delivered in our records. "
            "I can help start a refund review — please confirm the payment method "
            "used at checkout and any other details that will help us assess this."
            f"{confirm}"
        )
    if status == "packed":
        return (
            f"Hi {name}, thank you for writing in.{damage_ack}"
            f"Order {order_id} is currently packed and has not shipped yet. "
            "If you’d like, we can look into a cancellation request before it goes out — "
            "please confirm whether you’d like us to start that."
            f"{confirm}"
        )
    if status == "shipped":
        return (
            f"Hi {name}, thank you for reaching out.{damage_ack}"
            f"Order {order_id} is marked shipped. "
            "I can help explain cancellation or return options from here, "
            "though eligibility depends on courier and timing — "
            "please confirm how you’d like to proceed."
            f"{confirm}"
        )
    if status == "returned":
        return (
            f"Hi {name}, I’m sorry this order didn’t work out.{damage_ack}"
            f"Order {order_id} is marked returned in our system. "
            "I can help with the next steps for a refund review — "
            "please confirm the payment method used at checkout, "
            "and our team will take it forward from there."
            f"{confirm}"
        )
    return (
        f"Hi {name}, thank you for contacting us about order {order_id}.{damage_ack}"
        "Please share a little more detail and we’ll help review the next steps."
        f"{confirm}"
    )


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

    confirm = ""
    if older_ids:
        listed = ", ".join(older_ids)
        confirm = (
            f" I also see older shipment(s) still marked shipped ({listed}). "
            f"Please confirm whether you’re asking about {order_id} or one of those earlier orders."
        )

    if _is_refundish(intent):
        reply = _refund_reply(
            name=name,
            order_id=order_id,
            status=status,
            intent=intent,
            confirm=confirm,
        )
    else:
        reply = _status_update_reply(
            name=name,
            order_id=order_id,
            status=status,
            courier=courier,
            awb=awb,
            confirm=confirm,
        )

    if intent == "refund_damaged":
        api_intent = "refund"
    else:
        api_intent = intent

    return {"intent": api_intent, "reply": reply, "based_on_order_id": order_id}
