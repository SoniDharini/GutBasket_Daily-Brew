from part_c.database import get_connection
from part_c.services.ticket_service import list_open_tickets


def test_t501_packed_and_combined_warning(db_path, reference):
    with get_connection(db_path) as conn:
        payload = list_open_tickets(conn, reference=reference, page=1, per_page=20)
    tickets = {t["ticket_id"]: t for t in payload["tickets"]}
    t501 = tickets["T501"]
    assert t501["latest_order"]["order_id"] == "DB10233"
    assert t501["latest_order"]["status"] == "packed"
    assert len(t501["warnings"]) == 1
    assert "DB10231" in t501["warnings"][0]["detail"]
    assert "confirm" in t501["suggested_reply"].lower()
    assert "cannot invent" not in t501["suggested_reply"].lower()


def test_t502_refund_reply(db_path, reference):
    with get_connection(db_path) as conn:
        payload = list_open_tickets(conn, reference=reference, page=1, per_page=20)
    tickets = {t["ticket_id"]: t for t in payload["tickets"]}
    t502 = tickets["T502"]
    assert t502["latest_order"]["order_id"] == "DB10234"
    assert t502["latest_order"]["status"] == "returned"
    assert t502["reply_intent"] == "refund"
    assert "refund" in t502["suggested_reply"].lower()
    assert "will not invent" not in t502["suggested_reply"].lower()


def test_closed_excluded_and_pagination(db_path, reference):
    with get_connection(db_path) as conn:
        page1 = list_open_tickets(conn, reference=reference, page=1, per_page=10)
        all_open = list_open_tickets(conn, reference=reference, page=1, per_page=20)
        closed = conn.execute(
            "SELECT COUNT(*) c FROM tickets WHERE lower(status)='closed'"
        ).fetchone()["c"]
    assert all(t["status"].lower() == "open" for t in all_open["tickets"])
    assert page1["per_page"] == 10
    assert len(page1["tickets"]) <= 10
    assert closed >= 0
