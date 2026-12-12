"""Tests for metrics, cost formula, and pending manual scores."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from brewbuddy.metrics import (
    COST_FORMULA,
    compare_benchmarks,
    estimate_cost_per_1000_inr,
    format_comparison_table,
    load_manual_scores,
    score_summary,
    summarize_version,
)


def test_cost_pending_when_pricing_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("brewbuddy.metrics.config.PRICE_INPUT_USD_PER_M", "")
    monkeypatch.setattr("brewbuddy.metrics.config.PRICE_OUTPUT_USD_PER_M", "")
    monkeypatch.setattr("brewbuddy.metrics.config.USD_TO_INR", "")
    result = estimate_cost_per_1000_inr(1000.0, 100.0)
    assert result["status"] == "pending"
    assert result["cost_per_1000_INR"] is None


def test_cost_formula_calculation() -> None:
    # avg_in=1000, avg_out=0, price_in=$1/M, fx=80 → ₹80 per 1000 questions
    result = estimate_cost_per_1000_inr(
        1000,
        0,
        input_price_per_m=1.0,
        output_price_per_m=1.0,
        usd_to_inr=80.0,
    )
    assert result["status"] == "ok"
    assert result["cost_per_1000_INR"] == 80.0
    assert COST_FORMULA in result["formula"]


def test_summarize_includes_zero_token_rule_based() -> None:
    rows = [
        {
            "status": "ok",
            "input_tokens": 0,
            "output_tokens": 0,
            "latency_s": 0.001,
            "llm_calls": 0,
            "retry_attempts": 0,
            "strategy": "rule_based",
        },
        {
            "status": "ok",
            "input_tokens": 300,
            "output_tokens": 50,
            "latency_s": 0.5,
            "llm_calls": 1,
            "retry_attempts": 0,
            "strategy": "retrieval",
        },
    ]
    summary = summarize_version(rows, version="optimized")
    assert summary["avg_input_tokens"] == 150.0
    assert summary["avg_output_tokens"] == 25.0
    assert summary["measurement_complete"] is True
    assert summary["total_llm_calls"] == 1


def test_failed_requests_not_treated_as_zero_cost() -> None:
    rows = [
        {
            "status": "error",
            "input_tokens": None,
            "output_tokens": None,
            "latency_s": 1.0,
            "llm_calls": 1,
            "retry_attempts": 2,
            "strategy": "retrieval",
        }
    ]
    summary = summarize_version(rows, version="baseline")
    assert summary["measurement_complete"] is False
    assert "Q01" in summary["incomplete_token_measurements"]
    assert summary["failed"] == ["Q01"]


def test_manual_scores_all_pending() -> None:
    scores = load_manual_scores()
    assert len(scores) == 30
    assert all((r.get("good_or_bad") or "").lower() == "pending" for r in scores)
    baseline = score_summary(scores, version="baseline")
    optimized = score_summary(scores, version="optimized")
    assert baseline["pending"] == 15
    assert optimized["pending"] == 15
    assert baseline["good"] == 0
    assert optimized["scoring_complete"] is False


def test_pending_not_counted_as_good() -> None:
    rows = [
        {
            "question_id": "Q01",
            "version": "baseline",
            "good_or_bad": "pending",
            "reason": "",
            "expected_ref": "Q01",
        },
        {
            "question_id": "Q02",
            "version": "baseline",
            "good_or_bad": "good",
            "reason": "ok",
            "expected_ref": "Q02",
        },
    ]
    summary = score_summary(rows, version="baseline")
    assert summary["good"] == 1
    assert summary["pending"] == 1
    assert summary["scoring_complete"] is False


def test_compare_benchmarks_reads_real_files() -> None:
    comparison = compare_benchmarks()
    assert comparison["baseline"]["n_questions"] == 15
    assert comparison["optimized"]["n_questions"] == 15
    assert comparison["input_token_reduction_pct"] is not None
    assert comparison["input_token_reduction_pct"] > 0
    assert comparison["notes"]["cost_pending"] is True
    assert comparison["comparison_complete"] is False
    table = format_comparison_table(comparison)
    assert "pending" in table
    assert "Baseline" in table and "Optimized" in table


def test_truncated_and_failed_tracked(tmp_path: Path) -> None:
    rows = [
        {
            "status": "truncated",
            "truncated": True,
            "input_tokens": 100,
            "output_tokens": 50,
            "latency_s": 1.0,
            "llm_calls": 1,
            "retry_attempts": 0,
            "strategy": "retrieval",
        },
        {
            "status": "error",
            "truncated": False,
            "input_tokens": None,
            "output_tokens": None,
            "latency_s": 1.0,
            "llm_calls": 1,
            "retry_attempts": 1,
            "strategy": "retrieval",
        },
    ]
    summary = summarize_version(rows, version="baseline")
    assert summary["truncated"] == ["Q01"]
    assert summary["failed"] == ["Q02"]
