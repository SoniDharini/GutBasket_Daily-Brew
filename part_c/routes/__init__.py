"""Flask blueprints for Part C."""

from part_c.routes.order_routes import order_bp
from part_c.routes.ticket_routes import ticket_bp

__all__ = ["order_bp", "ticket_bp"]
