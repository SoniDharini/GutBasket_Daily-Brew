from datetime import datetime, timedelta

from part_c.database import get_connection
from part_c.services.flag_service import (
    customers_with_multiple_open_tickets,
    is_shipped_delay,
)


def test_exactly_seven_days_not_flagged():
    ref = datetime(2026, 12, 4, 12, 0, 0)
    created = (ref - timedelta(days=7)).isoformat(timespec="seconds")
    assert is_shipped_delay("shipped", created, reference=ref) is False


def test_less_than_seven_days_not_flagged():
    ref = datetime(2026, 12, 4, 12, 0, 0)
    created = (ref - timedelta(days=6, hours=23)).isoformat(timespec="seconds")
    assert is_shipped_delay("shipped", created, reference=ref) is False


def test_more_than_seven_days_flagged():
    ref = datetime(2026, 12, 4, 12, 0, 0)
    created = (ref - timedelta(days=7, seconds=1)).isoformat(timespec="seconds")
    assert is_shipped_delay("shipped", created, reference=ref) is True


def test_db10231_flagged_at_reference():
    # 2026-11-20 vs 2026-12-04 > 7 days
    ref = datetime(2026, 12, 4, 12, 0, 0)
    assert is_shipped_delay("shipped", "2026-11-20T10:12:00", reference=ref) is True


def test_non_shipped_not_flagged():
    ref = datetime(2026, 12, 4, 12, 0, 0)
    for status in ("packed", "delivered", "returned"):
        assert is_shipped_delay(status, "2026-01-01T00:00:00", reference=ref) is False


def test_multiple_open_tickets_flag(db_path):
    with get_connection(db_path) as conn:
        multi = customers_with_multiple_open_tickets(conn)
    assert any(m["open_ticket_count"] >= 2 for m in multi)
    assert not any(m["customer_phone"] == "9876500011" for m in multi)
