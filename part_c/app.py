"""Flask application for Part C support dashboard."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from flask import Flask, render_template

from part_c import config
from part_c.database import seed_database
from part_c.routes import order_bp, ticket_bp


def create_app(
    *,
    db_path: Path | None = None,
    reference_datetime: datetime | None = None,
    auto_seed: bool = False,
) -> Flask:
    app = Flask(
        __name__,
        template_folder=str(config.PART_C_DIR / "templates"),
        static_folder=str(config.PART_C_DIR / "static"),
    )
    app.config["DB_PATH"] = Path(db_path) if db_path else config.DB_PATH
    app.config["REFERENCE_DATETIME"] = reference_datetime

    if auto_seed and not app.config["DB_PATH"].is_file():
        if config.ORDERS_CSV.is_file() and config.TICKETS_CSV.is_file():
            seed_database(app.config["DB_PATH"])

    app.register_blueprint(order_bp)
    app.register_blueprint(ticket_bp)

    @app.get("/")
    def dashboard():
        return render_template("dashboard.html")

    return app


def main() -> None:
    # Ensure DB exists for local demo.
    if not config.DB_PATH.is_file():
        if not config.ORDERS_CSV.is_file():
            from part_c.scripts.generate_data import generate

            generate()
        seed_database()
    app = create_app(
        auto_seed=False,
        reference_datetime=config.get_reference_datetime(),
    )
    app.run(host="127.0.0.1", port=5000, debug=False)


if __name__ == "__main__":
    main()
