def test_stats_from_db(client):
    res = client.get("/api/stats")
    assert res.status_code == 200
    data = res.get_json()
    assert data["stats"]["total_orders"] == 1000


def test_search_api_asha(client):
    res = client.get("/api/search?q=9876500011")
    assert res.status_code == 200
    ids = [o["order_id"] for o in res.get_json()["orders"]]
    assert ids == ["DB10233", "DB10231"]


def test_tickets_api_pagination(client):
    res = client.get("/api/tickets?page=1&per_page=10")
    assert res.status_code == 200
    data = res.get_json()
    assert data["per_page"] == 10
    assert len(data["tickets"]) <= 10
    ids = [t["ticket_id"] for t in data["tickets"]]
    # May be on page 1 depending on sort; fetch all via larger page
    res2 = client.get("/api/tickets?page=1&per_page=20")
    ids2 = [t["ticket_id"] for t in res2.get_json()["tickets"]]
    assert "T501" in ids2 and "T502" in ids2


def test_flags_api(client):
    res = client.get("/api/flags?page=1&per_page=10")
    assert res.status_code == 200
    data = res.get_json()
    assert "delayed_shipments" in data
    assert data["per_page"] == 10


def test_dashboard_html(client):
    res = client.get("/")
    assert res.status_code == 200
    assert b"Support Desk" in res.data
    assert b"tickets-per-page" in res.data
