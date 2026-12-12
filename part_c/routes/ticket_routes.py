"""Ticket and flag API routes."""

from __future__ import annotations

from flask import Blueprint, current_app, jsonify

from part_c.database import get_connection
from part_c.services.flag_service import flag_summary
from part_c.services.ticket_service import list_open_tickets

ticket_bp = Blueprint("tickets", __name__)


@ticket_bp.get("/api/tickets")
def api_tickets():
    from flask import request

    db_path = current_app.config["DB_PATH"]
    reference = current_app.config.get("REFERENCE_DATETIME")
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 10, type=int)
    with get_connection(db_path) as conn:
        payload = list_open_tickets(
            conn, reference=reference, page=page, per_page=per_page
        )
    return jsonify({"ok": True, **payload}), 200


@ticket_bp.get("/api/flags")
def api_flags():
    from flask import request

    db_path = current_app.config["DB_PATH"]
    reference = current_app.config.get("REFERENCE_DATETIME")
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 10, type=int)
    with get_connection(db_path) as conn:
        summary = flag_summary(
            conn, reference=reference, page=page, per_page=per_page
        )
    return jsonify({"ok": True, **summary}), 200
