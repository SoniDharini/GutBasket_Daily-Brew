"""Interactive terminal chat helpers for baseline / optimized runners.

Display-only layer: reuses existing answer callables and never writes
benchmark result files.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional

from brewbuddy import config
from brewbuddy.kb_loader import load_kb
from brewbuddy.metrics import estimate_cost_per_1000_inr, pricing_is_configured


AnswerFn = Callable[[str], dict[str, Any]]


def estimate_turn_cost_inr(
    input_tokens: Optional[int],
    output_tokens: Optional[int],
) -> dict[str, Any]:
    """Estimated INR cost for one turn from provider token counts + .env pricing."""
    if input_tokens is None or output_tokens is None:
        return {
            "status": "pending",
            "cost_inr": None,
            "reason": "Token usage unavailable for this turn.",
        }
    if not pricing_is_configured():
        return {
            "status": "pending",
            "cost_inr": None,
            "reason": "Pricing not configured (PRICE_* / USD_TO_INR empty).",
        }
    # Reuse the same unit prices as the /1,000 formula, scaled to one question.
    per_1000 = estimate_cost_per_1000_inr(float(input_tokens), float(output_tokens))
    if per_1000.get("status") != "ok" or per_1000.get("cost_per_1000_INR") is None:
        return {
            "status": "pending",
            "cost_inr": None,
            "reason": per_1000.get("reason") or "Could not estimate cost.",
        }
    return {
        "status": "ok",
        "cost_inr": round(float(per_1000["cost_per_1000_INR"]) / 1000.0, 6),
    }


def resolve_kb_ids(result: dict[str, Any]) -> list[str]:
    """KB IDs used for this turn (actual retrieved list, or full KB for baseline)."""
    ids = result.get("retrieved_ids")
    if isinstance(ids, list) and ids:
        return [str(x) for x in ids]
    strategy = (result.get("strategy") or "").lower()
    if strategy in {"full_kb", "full_kb_fallback"}:
        return [e.id for e in load_kb()]
    if strategy == "rule_based":
        return []
    return []


def format_turn_report(result: dict[str, Any], *, mode: str) -> str:
    """Build a human-readable measurement block for one chat turn."""
    tin = result.get("input_tokens")
    tout = result.get("output_tokens")
    total = None
    if isinstance(tin, int) and isinstance(tout, int):
        total = tin + tout
    elif tin is not None and tout is not None:
        try:
            total = int(tin) + int(tout)
        except (TypeError, ValueError):
            total = None

    kb_ids = resolve_kb_ids(result)
    cost = estimate_turn_cost_inr(
        tin if isinstance(tin, int) else None,
        tout if isinstance(tout, int) else None,
    )
    if cost["status"] == "ok":
        cost_line = f"₹{cost['cost_inr']}"
    else:
        cost_line = f"pending ({cost.get('reason')})"

    lines = [
        "",
        f"=== Brew Buddy ({mode}) ===",
        f"Answer: {result.get('answer') or '(empty)'}",
        "",
        f"Strategy:           {result.get('strategy')}",
        f"Retrieved KB IDs:   {kb_ids if kb_ids else '(none)'}",
        f"KB entries used:    {len(kb_ids)}",
        f"Input tokens:       {tin if tin is not None else 'n/a'}",
        f"Output tokens:      {tout if tout is not None else 'n/a'}",
        f"Total tokens:       {total if total is not None else 'n/a'}",
        f"LLM calls:          {result.get('llm_calls')}",
        f"Latency (s):        {result.get('latency_s')}",
        f"Est. cost (INR):    {cost_line}",
        f"Status:             {result.get('status')}",
    ]
    if result.get("error"):
        lines.append(f"Error:              {result.get('error')}")
    lines.append("=" * 28)
    return "\n".join(lines)


def run_interactive_chat(*, mode: str, answer_fn: AnswerFn) -> None:
    """Read questions from stdin until 'exit'. Does not write result files."""
    print(f"Brew Buddy interactive chat [{mode}]")
    print("Type a question and press Enter. Type 'exit' to quit.")
    print("Benchmark result files are NOT modified in this mode.")
    print(f"Model: {config.GROQ_MODEL}")
    print()

    while True:
        try:
            raw = input("You> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye.")
            break
        if not raw:
            continue
        if raw.lower() in {"exit", "quit"}:
            print("Bye.")
            break
        result = answer_fn(raw)
        print(format_turn_report(result, mode=mode))
