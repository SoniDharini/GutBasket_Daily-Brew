"""Benchmark metadata, aggregates, cost estimates, and manual-score loading."""

from __future__ import annotations

import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean
from typing import Any, Optional

from brewbuddy import config

COST_FORMULA = (
    "cost_per_1000_INR = "
    "((avg_input_tokens * input_price_per_million + "
    "avg_output_tokens * output_price_per_million) / 1_000_000) "
    "* 1000 * USD_TO_INR"
)


def file_sha256(path: Path, length: int = 16) -> str:
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return digest[:length] if length else digest


def build_benchmark_metadata(*, version: str) -> dict[str, Any]:
    """Reproducibility metadata shared by baseline and optimized result files."""
    return {
        "version": version,
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "model": config.GROQ_MODEL,
        "temperature": config.GROQ_TEMPERATURE,
        "reasoning_effort": config.GROQ_REASONING_EFFORT,
        "max_completion_tokens": config.GROQ_MAX_COMPLETION_TOKENS,
        "kb_path": str(config.KB_PATH.relative_to(config.ROOT_DIR)).replace("\\", "/"),
        "kb_sha256_16": file_sha256(config.KB_PATH),
        "questions_path": str(config.QUESTIONS_PATH.relative_to(config.ROOT_DIR)).replace(
            "\\", "/"
        ),
        "questions_sha256_16": file_sha256(config.QUESTIONS_PATH),
        "expected_sha256_16": file_sha256(config.EXPECTED_PATH)
        if config.EXPECTED_PATH.is_file()
        else None,
        "latency_includes": (
            "classification, retrieval, LLM execution, and retry waits; "
            "excludes intentional between-question pauses"
        ),
        "pricing_configured": pricing_is_configured(),
        "cost_formula": COST_FORMULA,
    }


def pricing_is_configured() -> bool:
    return bool(
        _parse_float(config.PRICE_INPUT_USD_PER_M) is not None
        and _parse_float(config.PRICE_OUTPUT_USD_PER_M) is not None
        and _parse_float(config.USD_TO_INR) is not None
    )


def _parse_float(value: Any) -> Optional[float]:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def load_results_file(path: Path) -> dict[str, Any]:
    """Load a benchmark JSON file. Supports {metadata, results} or a bare list."""
    if not path.is_file():
        raise FileNotFoundError(f"Results file not found: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, list):
        return {"metadata": {}, "results": data}
    if isinstance(data, dict) and "results" in data:
        return data
    raise ValueError(f"Unrecognized results format in {path}")


def _avg(values: list[float]) -> Optional[float]:
    return round(mean(values), 4) if values else None


def estimate_cost_per_1000_inr(
    avg_input_tokens: Optional[float],
    avg_output_tokens: Optional[float],
    *,
    input_price_per_m: Optional[float] = None,
    output_price_per_m: Optional[float] = None,
    usd_to_inr: Optional[float] = None,
) -> dict[str, Any]:
    """Return cost estimate or pending when pricing config is incomplete."""
    pin = (
        input_price_per_m
        if input_price_per_m is not None
        else _parse_float(config.PRICE_INPUT_USD_PER_M)
    )
    pout = (
        output_price_per_m
        if output_price_per_m is not None
        else _parse_float(config.PRICE_OUTPUT_USD_PER_M)
    )
    fx = usd_to_inr if usd_to_inr is not None else _parse_float(config.USD_TO_INR)

    if (
        avg_input_tokens is None
        or avg_output_tokens is None
        or pin is None
        or pout is None
        or fx is None
    ):
        return {
            "status": "pending",
            "cost_per_1000_INR": None,
            "reason": "Missing pricing/exchange-rate configuration or incomplete token averages.",
            "pricing_date": config.PRICING_DATE or None,
            "formula": COST_FORMULA,
        }

    cost = (
        (
            avg_input_tokens * pin
            + avg_output_tokens * pout
        )
        / 1_000_000
    ) * 1000 * fx

    return {
        "status": "ok",
        "cost_per_1000_INR": round(cost, 4),
        "input_price_usd_per_m": pin,
        "output_price_usd_per_m": pout,
        "usd_to_inr": fx,
        "pricing_date": config.PRICING_DATE or None,
        "formula": COST_FORMULA,
    }


def summarize_version(results: list[dict[str, Any]], *, version: str) -> dict[str, Any]:
    """Aggregate token/latency/call stats. Includes zero-token rule-based rows."""
    n = len(results)
    incomplete = []
    failed = []
    truncated = []
    ok_rows = []

    input_vals: list[float] = []
    output_vals: list[float] = []
    latency_vals: list[float] = []
    cached_vals: list[float] = []
    cached_present = 0

    total_llm_calls = 0
    total_retries = 0

    for i, row in enumerate(results, 1):
        qid = f"Q{i:02d}"
        status = row.get("status")
        if status in {"error", "empty"}:
            failed.append(qid)
        if status == "truncated" or row.get("truncated"):
            truncated.append(qid)
        if status == "ok":
            ok_rows.append(qid)

        # Token averages: include zeros; exclude None (missing measurement).
        tin = row.get("input_tokens")
        tout = row.get("output_tokens")
        if tin is None or tout is None:
            if status != "ok" or row.get("strategy") != "rule_based":
                incomplete.append(qid)
        else:
            input_vals.append(float(tin))
            output_vals.append(float(tout))

        lat = row.get("latency_s")
        if lat is not None:
            latency_vals.append(float(lat))

        cached = row.get("cached_tokens")
        if cached is not None:
            cached_present += 1
            cached_vals.append(float(cached))

        total_llm_calls += int(row.get("llm_calls") or 0)
        total_retries += int(row.get("retry_attempts") or 0)

    avg_in = _avg(input_vals)
    avg_out = _avg(output_vals)
    cost = estimate_cost_per_1000_inr(avg_in, avg_out)

    measurement_complete = len(incomplete) == 0 and n > 0

    return {
        "version": version,
        "n_questions": n,
        "avg_input_tokens": avg_in,
        "avg_output_tokens": avg_out,
        "avg_latency_s": _avg(latency_vals),
        "total_llm_calls": total_llm_calls,
        "total_retry_attempts": total_retries,
        "failed": failed,
        "truncated": truncated,
        "ok_statuses": ok_rows,
        "incomplete_token_measurements": incomplete,
        "measurement_complete": measurement_complete,
        "cached_token_rows_present": cached_present,
        "avg_cached_tokens_when_present": _avg(cached_vals) if cached_vals else None,
        "cost": cost,
        "strategies": _count_by(results, "strategy"),
    }


def _count_by(results: list[dict[str, Any]], key: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    for row in results:
        k = str(row.get(key) or "unknown")
        counts[k] = counts.get(k, 0) + 1
    return counts


def load_manual_scores(path: Path | None = None) -> list[dict[str, str]]:
    path = path or config.MANUAL_SCORES_PATH
    if not path.is_file():
        return []
    with path.open(encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        return list(reader)


def score_summary(scores: list[dict[str, str]], *, version: str) -> dict[str, Any]:
    """Summarize manual scores for one version. Pending are not counted as good."""
    rows = [r for r in scores if r.get("version") == version]
    good = [r for r in rows if (r.get("good_or_bad") or "").strip().lower() == "good"]
    bad = [r for r in rows if (r.get("good_or_bad") or "").strip().lower() == "bad"]
    pending = [
        r
        for r in rows
        if (r.get("good_or_bad") or "").strip().lower() in {"", "pending"}
    ]
    other = [
        r
        for r in rows
        if (r.get("good_or_bad") or "").strip().lower()
        not in {"", "pending", "good", "bad"}
    ]
    evaluated = len(good) + len(bad)
    return {
        "version": version,
        "total_rows": len(rows),
        "good": len(good),
        "bad": len(bad),
        "pending": len(pending),
        "other": len(other),
        "evaluated": evaluated,
        "good_out_of_15": f"{len(good)}/{len(rows)}" if rows else "0/0",
        "scoring_complete": len(pending) == 0 and len(other) == 0 and len(rows) == 15,
    }


def pct_reduction(baseline: Optional[float], improved: Optional[float]) -> Optional[float]:
    if baseline is None or improved is None or baseline == 0:
        return None
    return round((1.0 - (improved / baseline)) * 100.0, 2)


def compare_benchmarks(
    baseline_path: Path | None = None,
    improved_path: Path | None = None,
    scores_path: Path | None = None,
) -> dict[str, Any]:
    """Dynamically compare baseline vs optimized using saved artifacts only."""
    baseline_path = baseline_path or config.RESULTS_BASELINE_PATH
    improved_path = improved_path or config.RESULTS_IMPROVED_PATH
    scores_path = scores_path or config.MANUAL_SCORES_PATH

    baseline_data = load_results_file(baseline_path)
    improved_data = load_results_file(improved_path)
    baseline_sum = summarize_version(baseline_data["results"], version="baseline")
    improved_sum = summarize_version(improved_data["results"], version="optimized")
    scores = load_manual_scores(scores_path)
    baseline_scores = score_summary(scores, version="baseline")
    improved_scores = score_summary(scores, version="optimized")

    base_cost = baseline_sum["cost"]
    imp_cost = improved_sum["cost"]
    cost_reduction = None
    if (
        base_cost.get("status") == "ok"
        and imp_cost.get("status") == "ok"
        and base_cost.get("cost_per_1000_INR")
    ):
        cost_reduction = pct_reduction(
            base_cost["cost_per_1000_INR"], imp_cost["cost_per_1000_INR"]
        )

    comparison_complete = (
        baseline_sum["measurement_complete"]
        and improved_sum["measurement_complete"]
        and baseline_scores["scoring_complete"]
        and improved_scores["scoring_complete"]
        and base_cost.get("status") == "ok"
        and imp_cost.get("status") == "ok"
    )

    return {
        "baseline": baseline_sum,
        "optimized": improved_sum,
        "baseline_manual": baseline_scores,
        "optimized_manual": improved_scores,
        "input_token_reduction_pct": pct_reduction(
            baseline_sum["avg_input_tokens"], improved_sum["avg_input_tokens"]
        ),
        "estimated_cost_reduction_pct": cost_reduction,
        "comparison_complete": comparison_complete,
        "notes": {
            "manual_scores_pending": (
                baseline_scores["pending"] + improved_scores["pending"]
            ),
            "cost_pending": base_cost.get("status") != "ok" or imp_cost.get("status") != "ok",
            "cached_tokens": (
                "Provider cached_tokens recorded when present in usage metadata. "
                "Published cache discounts are NOT applied unless explicitly configured; "
                "cost uses full prompt+completion token averages."
            ),
            "free_tier_vs_production": (
                "Actual free-tier spend may be $0 under Groq free limits; "
                "estimated cost_per_1000_INR is a production pricing projection only."
            ),
            "run_variance": (
                "Each version was benchmarked once; tokens/latency/quality can vary between runs."
            ),
        },
        "baseline_metadata": baseline_data.get("metadata", {}),
        "optimized_metadata": improved_data.get("metadata", {}),
        "formula": COST_FORMULA,
        "pricing_source": "https://groq.com/pricing",
    }


def format_comparison_table(comparison: dict[str, Any]) -> str:
    """Markdown comparison table; pending values labeled honestly."""
    b = comparison["baseline"]
    o = comparison["optimized"]
    bm = comparison["baseline_manual"]
    om = comparison["optimized_manual"]

    def tok(v: Optional[float]) -> str:
        return "n/a" if v is None else f"{v:.2f}"

    def cost(block: dict[str, Any]) -> str:
        if block.get("status") != "ok" or block.get("cost_per_1000_INR") is None:
            return "pending"
        return f"{block['cost_per_1000_INR']:.4f}"

    def good(summary: dict[str, Any]) -> str:
        if summary["pending"] or not summary["scoring_complete"]:
            return f"pending ({summary['good']} good / {summary['pending']} pending)"
        return f"{summary['good']}/15"

    rows = [
        "| Version | Avg input tokens | Avg output tokens | Est. cost per 1,000 questions (₹) | Avg latency (s) | Good answers (out of 15) |",
        "|---------|------------------|-------------------|----------------------------------|-----------------|--------------------------|",
        f"| Baseline | {tok(b['avg_input_tokens'])} | {tok(b['avg_output_tokens'])} | {cost(b['cost'])} | {tok(b['avg_latency_s'])} | {good(bm)} |",
        f"| Optimized | {tok(o['avg_input_tokens'])} | {tok(o['avg_output_tokens'])} | {cost(o['cost'])} | {tok(o['avg_latency_s'])} | {good(om)} |",
    ]
    return "\n".join(rows)
