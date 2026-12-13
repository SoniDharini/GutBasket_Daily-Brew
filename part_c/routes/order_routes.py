"""Order search API routes."""

from __future__ import annotations

from flask import Blueprint, current_app, jsonify, request

from part_c.database import get_connection
from part_c.services.order_service import dashboard_counts, search_orders

order_bp = Blueprint("orders", __name__)


@order_bp.get("/api/search")
def api_search():
    q = request.args.get("q", "")
    db_path = current_app.config["DB_PATH"]
    reference = current_app.config.get("REFERENCE_DATETIME")
    with get_connection(db_path) as conn:
        result = search_orders(conn, q, reference=reference)
    status = 200 if result["ok"] else 404
    if result.get("error") == "Search query is empty.":
        status = 400
    if result.get("error") and "Invalid phone" in (result.get("error") or ""):
        status = 400
    if result.get("error") and "normalize" in (result.get("error") or "").lower():
        status = 400
    return jsonify(result), status


@order_bp.get("/api/stats")
def api_stats():
    from part_c.services.format_utils import format_count

    db_path = current_app.config["DB_PATH"]
    reference = current_app.config.get("REFERENCE_DATETIME")
    with get_connection(db_path) as conn:
        counts = dashboard_counts(conn, reference=reference)
    display = {f"{key}_display": format_count(value) for key, value in counts.items()}
    return jsonify({"ok": True, "stats": {**counts, **display}}), 200
