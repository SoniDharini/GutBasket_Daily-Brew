"""Tests for optional Flask API (no live Groq; chat LLM mocked)."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

flask = pytest.importorskip("flask")

from brewbuddy.api import create_app  # noqa: E402
from brewbuddy.intent_classifier import ORDER_STATUS_RESPONSE  # noqa: E402


@pytest.fixture()
def client():
    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


def test_root_index(client) -> None:
    res = client.get("/")
    assert res.status_code == 200
    data = res.get_json()
    assert "endpoints" in data
    assert "GET /api/health" in data["endpoints"]


def test_health(client) -> None:
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.get_json()
    assert data["status"] == "ok"
    assert data["service"] == "brewbuddy"


def test_chat_requires_json(client) -> None:
    res = client.post("/api/chat", data="question=hi", content_type="text/plain")
    assert res.status_code == 415


def test_chat_validates_fields(client) -> None:
    res = client.post("/api/chat", json={"question": "", "mode": "baseline"})
    assert res.status_code == 400
    res = client.post("/api/chat", json={"question": "Hello", "mode": "turbo"})
    assert res.status_code == 400
    assert "baseline" in res.get_json()["allowed"]


def test_chat_optimized_order_shortcut_zero_llm(client) -> None:
    with patch("brewbuddy.api.routes.answer_improved") as mocked:
        mocked.return_value = {
            "question": "Where is my order?",
            "answer": ORDER_STATUS_RESPONSE,
            "input_tokens": 0,
            "output_tokens": 0,
            "llm_calls": 0,
            "strategy": "rule_based",
            "status": "ok",
        }
        res = client.post(
            "/api/chat",
            json={"question": "Where is my order?", "mode": "optimized"},
        )
    assert res.status_code == 200
    body = res.get_json()
    assert body["mode"] == "optimized"
    assert body["result"]["llm_calls"] == 0
    assert body["result"]["strategy"] == "rule_based"


def test_chat_baseline_uses_baseline_answer(client) -> None:
    with patch("brewbuddy.api.routes.baseline.answer") as mocked:
        mocked.return_value = {
            "question": "How do I make cold brew at home?",
            "answer": "1:8 steep 12-16h",
            "input_tokens": 1000,
            "output_tokens": 40,
            "status": "ok",
            "strategy": "full_kb",
            "llm_calls": 1,
        }
        res = client.post(
            "/api/chat",
            json={"question": "How do I make cold brew at home?", "mode": "baseline"},
        )
    assert res.status_code == 200
    assert res.get_json()["result"]["strategy"] == "full_kb"
    mocked.assert_called_once()


def test_evaluation_results_reads_saved_files_without_rerun(client) -> None:
    with (
        patch("brewbuddy.api.routes.baseline.run_baseline") as run_b,
        patch("brewbuddy.api.routes.answer_improved") as ans,
    ):
        res = client.get("/api/evaluation/results")
    run_b.assert_not_called()
    ans.assert_not_called()
    assert res.status_code == 200
    data = res.get_json()
    assert data["reran_benchmark"] is False
    assert data["status"] in {"ok", "partial", "pending"}
    if data["baseline_available"] and data["improved_available"]:
        assert "comparison" in data
        assert "comparison_table_markdown" in data
        assert "pending" in data["comparison_table_markdown"] or "Baseline" in data[
            "comparison_table_markdown"
        ]


def test_evaluation_pending_when_missing(client, tmp_path, monkeypatch) -> None:
    missing = tmp_path / "nope.json"
    monkeypatch.setattr("brewbuddy.api.routes.config.RESULTS_BASELINE_PATH", missing)
    monkeypatch.setattr("brewbuddy.api.routes.config.RESULTS_IMPROVED_PATH", missing)
    res = client.get("/api/evaluation/results")
    assert res.status_code == 200
    assert res.get_json()["status"] == "pending"
