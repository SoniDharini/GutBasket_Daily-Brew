"""Compare baseline vs optimized benchmark results and manual scores."""

from __future__ import annotations

import json
from pathlib import Path

from brewbuddy.config import ROOT_DIR
from brewbuddy.metrics import compare_benchmarks, format_comparison_table


def main() -> None:
    comparison = compare_benchmarks()
    table = format_comparison_table(comparison)

    print(table)
    print()
    print("Input-token reduction %:", comparison["input_token_reduction_pct"])
    print("Estimated cost reduction %:", comparison["estimated_cost_reduction_pct"])
    print("Comparison complete:", comparison["comparison_complete"])
    print("Manual pending rows:", comparison["notes"]["manual_scores_pending"])
    print("Cost pending:", comparison["notes"]["cost_pending"])
    print("Formula:", comparison["formula"])
    print("Pricing source:", comparison["pricing_source"])
    print()
    print("Baseline strategies:", comparison["baseline"].get("strategies"))
    print("Optimized strategies:", comparison["optimized"].get("strategies"))
    print(
        "Baseline LLM calls / retries:",
        comparison["baseline"]["total_llm_calls"],
        "/",
        comparison["baseline"]["total_retry_attempts"],
    )
    print(
        "Optimized LLM calls / retries:",
        comparison["optimized"]["total_llm_calls"],
        "/",
        comparison["optimized"]["total_retry_attempts"],
    )
    print()
    print("Notes:")
    for key, value in comparison["notes"].items():
        print(f"- {key}: {value}")

    out_path = ROOT_DIR / "comparison_latest.json"
    out_path.write_text(
        json.dumps(comparison, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print()
    print("wrote:", out_path.relative_to(ROOT_DIR))


if __name__ == "__main__":
    main()
