"""HTTP routes: health, chat, evaluation results (read-only)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from flask import Blueprint, jsonify, request

import baseline
from brewbuddy import config
from brewbuddy.improved import answer_improved
from brewbuddy.metrics import (
    compare_benchmarks,
    format_comparison_table,
    load_manual_scores,
    load_results_file,
    score_summary,
)

bp = Blueprint("api", __name__, url_prefix="/api")

_VALID_MODES = {"baseline", "optimized"}


@bp.get("/health")
def health() -> Any:
    return jsonify(
        {
            "status": "ok",
            "service": "brewbuddy",
            "model": config.GROQ_MODEL,
            "parts": ["B"],
        }
    ), 200


@bp.post("/chat")
def chat() -> Any:
    """Answer one question in baseline or optimized mode.

    Body JSON: {"question": "...", "mode": "baseline"|"optimized"}
    """
    if not request.is_json:
        return jsonify({"error": "Content-Type must be application/json"}), 415

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "Request body must be a JSON object"}), 400

    question = payload.get("question")
    mode = (payload.get("mode") or "").strip().lower()

    if not isinstance(question, str) or not question.strip():
        return jsonify({"error": "Field 'question' must be a non-empty string"}), 400
    if mode not in _VALID_MODES:
        return jsonify(
            {
                "error": "Field 'mode' must be 'baseline' or 'optimized'",
                "allowed": sorted(_VALID_MODES),
            }
        ), 400

    try:
        if mode == "baseline":
            result = baseline.answer(question.strip())
        else:
            result = answer_improved(question.strip())
    except Exception as exc:  # noqa: BLE001
        return jsonify(
            {
                "error": "Assistant failed to answer",
                "detail": str(exc),
                "mode": mode,
            }
        ), 502

    status_code = 200 if result.get("status") in {"ok", "truncated", "missing_usage"} else 502
    return jsonify({"mode": mode, "result": result}), status_code


@bp.get("/evaluation/results")
def evaluation_results() -> Any:
    """Read saved benchmark artifacts. Never re-runs the benchmark."""
    baseline_path = config.RESULTS_BASELINE_PATH
    improved_path = config.RESULTS_IMPROVED_PATH
    scores_path = config.MANUAL_SCORES_PATH

    baseline_available = baseline_path.is_file()
    improved_available = improved_path.is_file()
    scores_available = scores_path.is_file()

    if not baseline_available and not improved_available:
        return jsonify(
            {
                "status": "pending",
                "message": "No saved benchmark results found.",
                "baseline_path": _rel(baseline_path),
                "improved_path": _rel(improved_path),
            }
        ), 200

    payload: dict[str, Any] = {
        "status": "ok" if baseline_available and improved_available else "partial",
        "reran_benchmark": False,
        "baseline_available": baseline_available,
        "improved_available": improved_available,
        "manual_scores_available": scores_available,
    }

    if baseline_available:
        try:
            payload["baseline"] = load_results_file(baseline_path)
        except Exception as exc:  # noqa: BLE001
            payload["baseline_error"] = str(exc)
            payload["status"] = "partial"

    if improved_available:
        try:
            payload["optimized"] = load_results_file(improved_path)
        except Exception as exc:  # noqa: BLE001
            payload["optimized_error"] = str(exc)
            payload["status"] = "partial"

    if scores_available:
        scores = load_manual_scores(scores_path)
        payload["manual_scores"] = scores
        payload["manual_summary"] = {
            "baseline": score_summary(scores, version="baseline"),
            "optimized": score_summary(scores, version="optimized"),
        }
    else:
        payload["manual_scores"] = []
        payload["manual_summary"] = {
            "status": "pending",
            "message": "manual_scores.csv not found",
        }

    if baseline_available and improved_available:
        try:
            comparison = compare_benchmarks(
                baseline_path=baseline_path,
                improved_path=improved_path,
                scores_path=scores_path,
            )
            payload["comparison"] = comparison
            payload["comparison_table_markdown"] = format_comparison_table(comparison)
        except Exception as exc:  # noqa: BLE001
            payload["comparison_error"] = str(exc)

    return jsonify(payload), 200


def _rel(path: Path) -> str:
    try:
        return str(path.relative_to(config.ROOT_DIR)).replace("\\", "/")
    except ValueError:
        return str(path)
