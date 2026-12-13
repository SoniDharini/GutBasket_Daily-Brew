def test_stats_from_db(client):
    res = client.get("/api/stats")
    assert res.status_code == 200
    data = res.get_json()
    assert data["ok"] is True
    assert data["stats"]["total_orders"] == 1000
    assert data["stats"]["open_tickets"] == 17
    assert data["stats"]["delayed_shipments"] >= 1
    assert data["stats"]["multiple_open_ticket_customers"] >= 1


def test_search_api_asha(client):
    res = client.get("/api/search?q=9876500011")
    assert res.status_code == 200
    payload = res.get_json()
    ids = [o["order_id"] for o in payload["orders"]]
    assert ids == ["DB10233", "DB10231"]
    assert payload["orders"][0]["status_display"] == "Packed"
    assert payload["orders"][0]["total_amount_display"].startswith("₹")
    assert "Nov 2026" in payload["orders"][0]["created_at_display"]


def test_tickets_api_includes_t501_t502(client):
    res = client.get("/api/tickets?page=1&per_page=20")
    assert res.status_code == 200
    data = res.get_json()
    assert data["ok"] is True
    assert data["count"] == 17
    by_id = {t["ticket_id"]: t for t in data["tickets"]}
    assert "T501" in by_id and "T502" in by_id

    t501 = by_id["T501"]
    assert t501["latest_order"]["order_id"] == "DB10233"
    assert t501["latest_order"]["status"] == "packed"
    assert any("DB10231" in (w.get("detail") or "") for w in t501["warnings"])
    assert "DB10233" in t501["suggested_reply"]
    assert "cannot invent" not in t501["suggested_reply"].lower()

    t502 = by_id["T502"]
    assert t502["latest_order"]["order_id"] == "DB10234"
    assert t502["latest_order"]["status"] == "returned"
    assert t502["reply_intent"] == "refund"
    assert "refund" in t502["suggested_reply"].lower()


def test_tickets_api_pagination(client):
    res = client.get("/api/tickets?page=1&per_page=10")
    assert res.status_code == 200
    data = res.get_json()
    assert data["per_page"] == 10
    assert len(data["tickets"]) <= 10
    assert data["total_pages"] >= 2
    # Frontend contract fields
    sample = data["tickets"][0]
    for key in (
        "ticket_id",
        "customer_name",
        "customer_phone",
        "channel",
        "message",
        "suggested_reply",
        "warnings",
        "flags",
        "latest_order",
        "created_at_display",
    ):
        assert key in sample


def test_tickets_page1_includes_samples_with_default_sort(client):
    """Oldest-first sort keeps original samples on early pages."""
    res = client.get("/api/tickets?page=1&per_page=10")
    ids = [t["ticket_id"] for t in res.get_json()["tickets"]]
    assert "T501" in ids
    assert "T502" in ids


def test_flags_api(client):
    res = client.get("/api/flags?page=1&per_page=10")
    assert res.status_code == 200
    data = res.get_json()
    assert data["ok"] is True
    assert "delayed_shipments" in data
    assert data["per_page"] == 10
    assert data["counts"]["delayed_shipments"] == data["counts"]["delayed_shipments"]
    assert data["counts"]["delayed_shipments"] >= 1
    assert data["counts"]["multiple_open_ticket_customers"] >= 1
    assert "created_at" in data["limitation"]
    if data["delayed_shipments"]:
        detail = data["delayed_shipments"][0]["flags"][0]["detail"]
        assert "still marked shipped" in detail
        assert "potential shipping delay" in detail.lower()


def test_dashboard_html_has_server_stats_and_controls(client):
    res = client.get("/")
    assert res.status_code == 200
    html = res.data.decode("utf-8")
    assert "Support Desk" in html
    assert "tickets-per-page" in html
    assert "stat-orders" in html
    # Server-rendered counts with thousands separators (not placeholder dashes alone)
    assert ">1,000<" in html or ">1000<" in html
    assert "dashboard.js" in html


def test_multi_ticket_warning_on_ticket_payload(client):
    res = client.get("/api/tickets?page=1&per_page=20")
    tickets = res.get_json()["tickets"]
    flagged = [
        t
        for t in tickets
        if any(f.get("code") == "multiple_open_tickets" for f in t.get("flags") or [])
    ]
    assert flagged, "expected at least one multi-open-ticket badge"
