from part_c.database import connect, list_indexes, seed_database


def test_seed_idempotent(db_path):
    n1, t1 = seed_database(db_path)
    n2, t2 = seed_database(db_path)
    assert n1 == n2 == 1000
    assert t1 == t2 == 17
    with connect(db_path) as conn:
        assert conn.execute("SELECT COUNT(*) c FROM orders").fetchone()["c"] == 1000
        assert conn.execute("SELECT COUNT(*) c FROM tickets").fetchone()["c"] == 17


def test_indexes_exist(db_path):
    with connect(db_path) as conn:
        names = list_indexes(conn)
    assert "idx_orders_phone_created" in names
    assert "idx_tickets_phone_status" in names
    assert "idx_orders_awb_unique" in names


def test_original_samples_verbatim(db_path):
    with connect(db_path) as conn:
        o31 = conn.execute("SELECT * FROM orders WHERE order_id='DB10231'").fetchone()
        assert dict(o31) == {
            **{k: o31[k] for k in o31.keys()},
        }
        assert o31["customer_name"] == "Asha R"
        assert o31["customer_phone"] == "9876500011"
        assert o31["created_at"] == "2026-11-20T10:12:00"
        assert o31["product"] == "Cold Brew 6-pack"
        assert o31["quantity"] == 1
        assert float(o31["total_amount"]) == 540
        assert o31["awb"] == "DL883201"
        assert o31["courier"] == "Delhivery"
        assert o31["pincode"] == "560034"

        o32 = conn.execute("SELECT * FROM orders WHERE order_id='DB10232'").fetchone()
        assert o32["customer_name"] == "Rohit K"
        assert o32["customer_phone"] == "9876500022"
        assert o32["status"] == "delivered"

        o33 = conn.execute("SELECT * FROM orders WHERE order_id='DB10233'").fetchone()
        assert o33["product"] == "Instant Coffee"
        assert o33["quantity"] == 3
        assert float(o33["total_amount"]) == 747
        assert o33["status"] == "packed"

        o34 = conn.execute("SELECT * FROM orders WHERE order_id='DB10234'").fetchone()
        assert o34["customer_name"] == "Meera S"
        assert o34["customer_phone"] == "9876500033"
        assert o34["awb"] == "DL883355"

        t501 = conn.execute("SELECT * FROM tickets WHERE ticket_id='T501'").fetchone()
        assert t501["message"] == "where is my order??"
        assert t501["channel"] == "whatsapp"
        t502 = conn.execute("SELECT * FROM tickets WHERE ticket_id='T502'").fetchone()
        assert t502["message"] == "I never got my coffee, refund please"
        assert t502["customer_phone"] == "9876500033"

        # No extra orders for original phones
        asha_n = conn.execute(
            "SELECT COUNT(*) c FROM orders WHERE customer_phone='9876500011'"
        ).fetchone()["c"]
        assert asha_n == 2


def test_unique_ids_and_awbs(db_path):
    with connect(db_path) as conn:
        assert conn.execute("SELECT COUNT(DISTINCT order_id) c FROM orders").fetchone()["c"] == 1000
        awbs = [
            r["awb"]
            for r in conn.execute(
                "SELECT awb FROM orders WHERE awb IS NOT NULL AND awb != ''"
            ).fetchall()
        ]
        assert len(awbs) == len(set(awbs))
