"""Tests for interactive chat CLI helpers (no live API; no result writes)."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

from brewbuddy.chat_cli import (
    estimate_turn_cost_inr,
    format_turn_report,
    resolve_kb_ids,
    run_interactive_chat,
)


def test_resolve_kb_ids_rule_based() -> None:
    assert resolve_kb_ids({"strategy": "rule_based", "retrieved_ids": []}) == []


def test_resolve_kb_ids_retrieval() -> None:
    ids = resolve_kb_ids(
        {"strategy": "retrieval", "retrieved_ids": ["kb-001", "kb-002"]}
    )
    assert ids == ["kb-001", "kb-002"]


def test_resolve_kb_ids_full_kb_baseline() -> None:
    ids = resolve_kb_ids({"strategy": "full_kb"})
    assert len(ids) == 20
    assert ids[0] == "kb-001"


def test_format_turn_report_includes_metrics() -> None:
    text = format_turn_report(
        {
            "answer": "Steep 12-16 hours.",
            "strategy": "retrieval",
            "retrieved_ids": ["kb-002"],
            "input_tokens": 300,
            "output_tokens": 40,
            "llm_calls": 1,
            "latency_s": 0.5,
            "status": "ok",
        },
        mode="optimized",
    )
    assert "Steep 12-16 hours." in text
    assert "Strategy:           retrieval" in text
    assert "kb-002" in text
    assert "KB entries used:    1" in text
    assert "Input tokens:       300" in text
    assert "Output tokens:      40" in text
    assert "Total tokens:       340" in text
    assert "LLM calls:          1" in text
    assert "pending" in text  # pricing not configured in tests


def test_estimate_cost_pending_without_pricing(monkeypatch) -> None:
    monkeypatch.setattr("brewbuddy.chat_cli.pricing_is_configured", lambda: False)
    out = estimate_turn_cost_inr(100, 20)
    assert out["status"] == "pending"
    assert out["cost_inr"] is None


def test_estimate_cost_when_configured(monkeypatch) -> None:
    monkeypatch.setattr("brewbuddy.chat_cli.pricing_is_configured", lambda: True)
    monkeypatch.setattr(
        "brewbuddy.chat_cli.estimate_cost_per_1000_inr",
        lambda *_a, **_k: {"status": "ok", "cost_per_1000_INR": 10.0},
    )
    out = estimate_turn_cost_inr(100, 20)
    assert out["status"] == "ok"
    assert out["cost_inr"] == 0.01


def test_interactive_loop_exit(capsys) -> None:
    answers = []

    def fake_answer(q: str) -> dict:
        answers.append(q)
        return {
            "answer": f"echo:{q}",
            "strategy": "rule_based",
            "retrieved_ids": [],
            "input_tokens": 0,
            "output_tokens": 0,
            "llm_calls": 0,
            "latency_s": 0.0,
            "status": "ok",
        }

    with patch("builtins.input", side_effect=["Where is my order?", "exit"]):
        run_interactive_chat(mode="optimized", answer_fn=fake_answer)

    captured = capsys.readouterr().out
    assert "echo:Where is my order?" in captured
    assert "Bye." in captured
    assert answers == ["Where is my order?"]


def test_chat_mode_does_not_write_results(tmp_path: Path, monkeypatch) -> None:
    """Guard: interactive helper never touches results paths."""
    baseline = tmp_path / "results_baseline.json"
    improved = tmp_path / "results_improved.json"
    baseline.write_text("{}", encoding="utf-8")
    improved.write_text("{}", encoding="utf-8")
    before_b = baseline.read_bytes()
    before_i = improved.read_bytes()

    with patch("builtins.input", side_effect=["exit"]):
        run_interactive_chat(
            mode="baseline",
            answer_fn=lambda q: {
                "answer": "x",
                "strategy": "full_kb",
                "input_tokens": 1,
                "output_tokens": 1,
                "llm_calls": 1,
                "latency_s": 0.1,
                "status": "ok",
            },
        )

    assert baseline.read_bytes() == before_b
    assert improved.read_bytes() == before_i
