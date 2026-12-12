from part_c.database import get_connection
from part_c.services.order_service import search_orders


def test_asha_exactly_two_orders_newest_first(db_path, reference):
    with get_connection(db_path) as conn:
        r = search_orders(conn, "9876500011", reference=reference)
    assert r["ok"]
    ids = [o["order_id"] for o in r["orders"]]
    assert ids == ["DB10233", "DB10231"]
    assert r["customer"]["customer_name"] == "Asha R"
    assert "₹" in r["orders"][0]["total_amount_display"]


def test_plus91_same_as_local(db_path, reference):
    with get_connection(db_path) as conn:
        a = search_orders(conn, "9876500011", reference=reference)
        b = search_orders(conn, "+91 98765 00011", reference=reference)
    assert [o["order_id"] for o in a["orders"]] == [o["order_id"] for o in b["orders"]]


def test_order_id_and_awb_same_history(db_path, reference):
    with get_connection(db_path) as conn:
        by_id = search_orders(conn, "DB10231", reference=reference)
        by_awb = search_orders(conn, "DL883201", reference=reference)
    assert [o["order_id"] for o in by_id["orders"]] == ["DB10233", "DB10231"]
    assert [o["order_id"] for o in by_awb["orders"]] == ["DB10233", "DB10231"]


def test_rohit_delivered(db_path, reference):
    with get_connection(db_path) as conn:
        r = search_orders(conn, "9876500022", reference=reference)
    assert r["ok"]
    assert r["customer"]["customer_name"] == "Rohit K"
    assert len(r["orders"]) == 1
    assert r["orders"][0]["order_id"] == "DB10232"
    assert r["orders"][0]["status"] == "delivered"


def test_meera_returned(db_path, reference):
    with get_connection(db_path) as conn:
        r = search_orders(conn, "9876500033", reference=reference)
    assert r["ok"]
    assert r["customer"]["customer_name"] == "Meera S"
    assert r["orders"][0]["order_id"] == "DB10234"
    assert r["orders"][0]["status"] == "returned"


def test_empty_and_unknown(db_path, reference):
    with get_connection(db_path) as conn:
        assert search_orders(conn, "  ", reference=reference)["ok"] is False
        assert search_orders(conn, "DB99999", reference=reference)["ok"] is False


def test_sql_injection_safe(db_path, reference):
    with get_connection(db_path) as conn:
        search_orders(conn, "9876500011'; DROP TABLE orders;--", reference=reference)
        count = conn.execute("SELECT COUNT(*) c FROM orders").fetchone()["c"]
    assert count == 1000
