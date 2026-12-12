from part_c.services.reply_service import detect_intent, suggest_reply


def test_intent_detection():
    assert detect_intent("I never got my coffee, refund please") == "refund"
    assert detect_intent("where is my order??") == "delivery_delay"


def test_no_developer_language():
    reply = suggest_reply(
        customer_name="Asha R",
        message="where is my order??",
        latest_order={
            "order_id": "DB10233",
            "status": "packed",
            "courier": None,
            "awb": None,
            "product": "Instant Coffee",
        },
        older_shipped_order_ids=["DB10231"],
    )
    text = reply["reply"].lower()
    assert "cannot invent" not in text
    assert "will not invent" not in text
    assert "none" not in text
    assert "db10231" in text
    assert "confirm" in text


def test_shipped_includes_courier_awb():
    reply = suggest_reply(
        customer_name="Asha R",
        message="track please",
        latest_order={
            "order_id": "DB10231",
            "status": "shipped",
            "courier": "Delhivery",
            "awb": "DL883201",
            "product": "Cold Brew 6-pack",
        },
    )
    assert "Delhivery" in reply["reply"]
    assert "DL883201" in reply["reply"]


def test_refund_professional():
    reply = suggest_reply(
        customer_name="Meera S",
        message="I never got my coffee, refund please",
        latest_order={
            "order_id": "DB10234",
            "status": "returned",
            "courier": "Delhivery",
            "awb": "DL883355",
            "product": "Cold Brew 6-pack",
        },
    )
    assert reply["intent"] == "refund"
    assert "refund" in reply["reply"].lower()
