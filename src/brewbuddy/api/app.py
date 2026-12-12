"""Flask application factory."""

from __future__ import annotations

from flask import Flask, jsonify

from brewbuddy.api.routes import bp


def create_app() -> Flask:
    app = Flask(__name__)
    app.register_blueprint(bp)

    @app.get("/")
    def index():
        """Browser-friendly index — API routes live under /api/*."""
        return jsonify(
            {
                "service": "brewbuddy",
                "message": "Brew Buddy API is running. Use the endpoints below.",
                "endpoints": {
                    "GET /api/health": "Liveness check",
                    "POST /api/chat": {
                        "body": {
                            "question": "string",
                            "mode": "baseline | optimized",
                        }
                    },
                    "GET /api/evaluation/results": (
                        "Saved benchmark + manual scores (never re-runs)"
                    ),
                },
            }
        ), 200

    return app


def main() -> None:
    app = create_app()
    # Local/dev only — no auth by design for this assessment API.
    app.run(host="127.0.0.1", port=5000, debug=False)


if __name__ == "__main__":
    main()
