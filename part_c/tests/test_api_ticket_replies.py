"""API-level regression: every open ticket reply must match real order status."""

from __future__ import annotations

import re

import pytest

from part_c.services.format_utils import format_datetime
from part_c.services.reply_service import detect_intent, suggest_reply


_STATUSES = ("packed", "shipped", "delivered", "returned")
_MESSAGES = {
    "delivery_update": "Could you share an update on my order?",
    "refund": "I want a refund please",
    "damaged": "I want a refund for a damaged bottle.",
}

# Confirmed dashboard tickets that previously contradicted status under the old bug.
_AFFECTED = ("T508", "T515", "T506", "T503", "T511", "T504", "T510", "T514")


def _status_phrase(status: str) -> str:
    if status == "packed":
        return "packed"
    return f"marked {status}"


def test_reference_date_display_format():
    assert format_datetime("2026-12-04T12:00:00") == "4 Dec 2026, 12:00 PM"


@pytest.mark.parametrize("status", _STATUSES)
@pytest.mark.parametrize("intent_key,message", list(_MESSAGES.items()))
def test_twelve_status_intent_combinations(status, intent_key, message):
    result = suggest_reply(
        customer_name="Patel",
        message=message,
        latest_order={
            "order_id": "DB77777",
            "status": status,
            "courier": "Delhivery",
            "awb": "DL777777",
            "product": "Beans 250g",
        },
    )
    text = result["reply"].lower()
    assert _status_phrase(status) in text
    for other in _STATUSES:
        if other == status:
            continue
        assert f"marked {other}" not in text
    if intent_key == "damaged":
        assert "damaged" in text
    if intent_key == "refund" and status == "returned":
        assert "refund" in text
    if intent_key == "delivery_update" and status == "returned":
        assert "assistance" in text
        assert "payment method used at checkout" not in text


def test_all_seventeen_api_ticket_replies_match_status(client):
    res = client.get("/api/tickets?page=1&per_page=20")
    assert res.status_code == 200
    data = res.get_json()
    assert data["count"] == 17
    tickets = data["tickets"]
    assert len(tickets) == 17

    for t in tickets:
        lo = t["latest_order"]
        assert lo is not None, t["ticket_id"]
        status = (lo.get("status") or "").lower()
        order_id = (lo.get("order_id") or "").lower()
        reply = (t.get("suggested_reply") or "").lower()
        assert status in _STATUSES, t["ticket_id"]
        assert _status_phrase(status) in reply, (
            f"{t['ticket_id']} reply missing real status {status}: {reply[:160]}"
        )
        # Never invent "returned" for a non-returned latest order (old bug fingerprint).
        if status != "returned":
            assert f"order {order_id} is marked returned" not in reply
            assert "i’m sorry your order didn’t work out" not in reply
            assert "is marked returned in our system" not in reply


def test_affected_tickets_via_api(client):
    res = client.get("/api/tickets?page=1&per_page=20")
    by_id = {t["ticket_id"]: t for t in res.get_json()["tickets"]}
    for tid in _AFFECTED:
        assert tid in by_id, tid

    expectations = {
        "T508": "delivered",
        "T515": "shipped",
        "T506": "shipped",
        "T503": "shipped",
        "T511": "shipped",
        "T504": "shipped",
        "T510": "delivered",
        "T514": "returned",
    }
    for tid, status in expectations.items():
        t = by_id[tid]
        assert t["latest_order"]["status"] == status
        reply = t["suggested_reply"].lower()
        assert _status_phrase(status) in reply
        if tid == "T514":
            assert detect_intent(t["message"]) == "delivery_delay"
            assert "payment method used at checkout" not in reply
            assert "assistance" in reply
        if tid in {"T508", "T515", "T506", "T503", "T511", "T504", "T510"}:
            assert "marked returned" not in reply
            assert "damaged" in reply


def test_flags_reference_display_and_delay_age(client):
    res = client.get("/api/flags?page=1&per_page=10")
    data = res.get_json()
    assert data["reference_datetime_display"] == "4 Dec 2026, 12:00 PM"
    assert data["delayed_shipments"]
    detail = data["delayed_shipments"][0]["flags"][0]["detail"]
    assert re.search(
        r"Order created \d+ days ago; still marked shipped — potential shipping delay\.",
        detail,
    )
