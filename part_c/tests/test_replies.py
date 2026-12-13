import pytest

from part_c.database import get_connection
from part_c.services.reply_service import detect_intent, suggest_reply
from part_c.services.ticket_service import list_open_tickets


def _order(status: str, order_id: str = "DB99999", **extra):
    base = {
        "order_id": order_id,
        "status": status,
        "courier": "Delhivery",
        "awb": "DL000001",
        "product": "Cold Brew 6-pack",
    }
    base.update(extra)
    return base


def test_intent_detection():
    assert detect_intent("I never got my coffee, refund please") == "refund"
    assert detect_intent("where is my order??") == "delivery_delay"
    assert detect_intent("I want a refund for a damaged bottle.") == "refund_damaged"
    assert detect_intent("Could you share an update on my order?") == "delivery_delay"
    assert detect_intent("The bottle was damaged") == "damaged"


def test_no_developer_language():
    reply = suggest_reply(
        customer_name="Asha R",
        message="where is my order??",
        latest_order=_order("packed", "DB10233", courier="", awb=""),
        older_shipped_order_ids=["DB10231"],
    )
    text = reply["reply"].lower()
    assert "cannot invent" not in text
    assert "will not invent" not in text
    assert "none" not in text
    assert "db10231" in text
    assert "confirm" in text
    assert "packed" in text
    assert "returned" not in text


def test_shipped_includes_courier_awb():
    reply = suggest_reply(
        customer_name="Asha R",
        message="track please",
        latest_order=_order("shipped", "DB10231"),
    )
    assert "Delhivery" in reply["reply"]
    assert "DL000001" in reply["reply"]
    assert "shipped" in reply["reply"].lower()


def test_refund_returned_professional():
    reply = suggest_reply(
        customer_name="Meera S",
        message="I never got my coffee, refund please",
        latest_order=_order("returned", "DB10234"),
    )
    assert reply["intent"] == "refund"
    assert "refund" in reply["reply"].lower()
    assert "returned" in reply["reply"].lower()


@pytest.mark.parametrize(
    "status,message,must_include,must_exclude",
    [
        (
            "delivered",
            "where is my order??",
            ["delivered"],
            ["returned", "refund review"],
        ),
        (
            "packed",
            "where is my order??",
            ["packed"],
            ["returned"],
        ),
        (
            "shipped",
            "track my shipment",
            ["shipped", "delhivery"],
            ["returned"],
        ),
        (
            "returned",
            "Could you share an update on my order?",
            ["returned"],
            ["is marked returned in our system. i can help with the next steps for a refund review"],
        ),
        (
            "delivered",
            "I want a refund please",
            ["delivered", "refund"],
            ["marked returned"],
        ),
        (
            "packed",
            "I want a refund please",
            ["packed", "cancellation"],
            ["marked returned"],
        ),
        (
            "shipped",
            "I want a refund please",
            ["shipped", "cancellation or return"],
            ["marked returned"],
        ),
        (
            "returned",
            "I want a refund please",
            ["returned", "refund"],
            ["marked delivered", "marked shipped", "packed and"],
        ),
        (
            "delivered",
            "I want a refund for a damaged bottle.",
            ["delivered", "damaged", "refund"],
            ["marked returned"],
        ),
        (
            "packed",
            "The item was damaged",
            ["packed", "damaged"],
            ["marked returned"],
        ),
        (
            "shipped",
            "I want a refund for a damaged bottle.",
            ["shipped", "damaged"],
            ["marked returned"],
        ),
        (
            "returned",
            "damaged bottle, need help",
            ["returned", "damaged"],
            ["marked delivered"],
        ),
    ],
)
def test_status_and_intent_matrix(status, message, must_include, must_exclude):
    result = suggest_reply(
        customer_name="Test Customer",
        message=message,
        latest_order=_order(status, "DB88888"),
    )
    text = result["reply"].lower()
    for needle in must_include:
        assert needle.lower() in text, f"expected {needle!r} in reply for {status=}"
    for needle in must_exclude:
        assert needle.lower() not in text, f"did not expect {needle!r} for {status=}"
    # Reply must never invent a conflicting primary status phrase.
    for other in ("packed", "shipped", "delivered", "returned"):
        if other == status:
            continue
        assert f"marked {other}" not in text


def test_specific_ticket_replies(db_path, reference):
    with get_connection(db_path) as conn:
        payload = list_open_tickets(conn, reference=reference, page=1, per_page=20)
    by_id = {t["ticket_id"]: t for t in payload["tickets"]}

    t501 = by_id["T501"]
    assert t501["latest_order"]["order_id"] == "DB10233"
    assert t501["latest_order"]["status"] == "packed"
    assert "packed" in t501["suggested_reply"].lower()
    assert "returned" not in t501["suggested_reply"].lower()
    assert any("DB10231" in (w.get("detail") or "") for w in t501["warnings"])

    t502 = by_id["T502"]
    assert t502["latest_order"]["order_id"] == "DB10234"
    assert t502["latest_order"]["status"] == "returned"
    assert "returned" in t502["suggested_reply"].lower()
    assert "refund" in t502["suggested_reply"].lower()

    t510 = by_id["T510"]
    assert t510["latest_order"]["order_id"] == "DB10478"
    assert t510["latest_order"]["status"] == "delivered"
    assert "delivered" in t510["suggested_reply"].lower()
    assert "marked returned" not in t510["suggested_reply"].lower()
    assert "damaged" in t510["suggested_reply"].lower()

    t514 = by_id["T514"]
    assert t514["latest_order"]["status"] == "returned"
    assert "returned" in t514["suggested_reply"].lower()
    assert "refund review — please confirm the payment method" not in t514[
        "suggested_reply"
    ].lower()
    assert "what assistance" in t514["suggested_reply"].lower()

    t515 = by_id["T515"]
    assert t515["latest_order"]["order_id"] == "DB10931"
    assert t515["latest_order"]["status"] == "shipped"
    assert "shipped" in t515["suggested_reply"].lower()
    assert "marked returned" not in t515["suggested_reply"].lower()
