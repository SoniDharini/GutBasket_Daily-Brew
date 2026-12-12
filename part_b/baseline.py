"""baseline.py: the naive version. Sends the WHOLE knowledge base every time.

Preserves the assignment starter architecture. Necessary changes only:
- Groq integration via shared llm_service
- Load kb/knowledge_base.json through shared kb_loader (no glob)
- Shared context formatting (identical for baseline and optimized)
- Reliable UTF-8 paths relative to the repository root
- Error handling and measurement fields for honest benchmarking
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from brewbuddy.config import QUESTIONS_PATH, RESULTS_BASELINE_PATH, ROOT_DIR
from brewbuddy.kb_loader import format_entries, load_kb
from brewbuddy.llm_service import LLMService, get_llm_service
from brewbuddy.metrics import build_benchmark_metadata
from brewbuddy.prompts import BASELINE_SYSTEM_PROMPT

SYSTEM_PROMPT = BASELINE_SYSTEM_PROMPT


def load_kb_text() -> str:
    """Load all KB entries and format them with the shared formatter."""
    entries = load_kb()
    return format_entries(entries)


def call_llm(system: str, user: str, service: LLMService | None = None):
    """Call Groq through the shared service.

    Returns: (answer_text, input_tokens, output_tokens, meta_dict)
    Token counts are provider-reported. meta includes finish_reason, status, etc.
    """
    svc = service or get_llm_service()
    result = svc.complete(system, user)
    meta = {
        "finish_reason": result.finish_reason,
        "status": result.status,
        "error": result.error,
        "llm_calls": result.llm_calls,
        "retry_attempts": result.retry_attempts,
        "cached_tokens": result.cached_tokens,
        "truncated": result.truncated,
        "model": result.model,
        "raw_usage": result.raw_usage,
    }
    return result.answer, result.input_tokens, result.output_tokens, meta


def answer(question: str, service: LLMService | None = None) -> dict[str, Any]:
    """Answer one question with the full knowledge base in the system prompt."""
    kb = load_kb_text()
    system = SYSTEM_PROMPT.format(kb=kb)
    start = time.perf_counter()
    try:
        text, tok_in, tok_out, meta = call_llm(system, question, service=service)
        latency = round(time.perf_counter() - start, 4)
        status = meta["status"]
        return {
            "question": question,
            "answer": text,
            "input_tokens": tok_in,
            "output_tokens": tok_out,
            "cached_tokens": meta["cached_tokens"],
            "latency_s": latency,
            "llm_calls": meta["llm_calls"],
            "retry_attempts": meta["retry_attempts"],
            "finish_reason": meta["finish_reason"],
            "truncated": meta["truncated"],
            "status": status,
            "error": meta["error"],
            "model": meta["model"],
            "strategy": "full_kb",
            "raw_usage": meta["raw_usage"],
        }
    except Exception as exc:  # noqa: BLE001
        latency = round(time.perf_counter() - start, 4)
        return {
            "question": question,
            "answer": "",
            "input_tokens": None,
            "output_tokens": None,
            "cached_tokens": None,
            "latency_s": latency,
            "llm_calls": 0,
            "retry_attempts": 0,
            "finish_reason": None,
            "truncated": False,
            "status": "error",
            "error": str(exc),
            "model": "",
            "strategy": "full_kb",
            "raw_usage": {},
        }


def run_baseline(
    questions_path: Path | None = None,
    results_path: Path | None = None,
    *,
    pause_s: float = 0.0,
) -> dict[str, Any]:
    """Run baseline over questions file. Between-question pauses are not timed."""
    qpath = questions_path or QUESTIONS_PATH
    rpath = results_path or RESULTS_BASELINE_PATH
    questions = [
        q.strip()
        for q in qpath.read_text(encoding="utf-8").splitlines()
        if q.strip() and not q.strip().startswith("#")
    ]
    service = get_llm_service()
    results: list[dict[str, Any]] = []
    for i, question in enumerate(questions):
        print(f"[{i + 1}/{len(questions)}] {question[:60]}...", flush=True)
        row = answer(question, service=service)
        results.append(row)
        print(
            f"  status={row['status']} in={row['input_tokens']} "
            f"out={row['output_tokens']} latency={row['latency_s']}s",
            flush=True,
        )
        if pause_s > 0 and i < len(questions) - 1:
            time.sleep(pause_s)

    payload = {
        "metadata": build_benchmark_metadata(version="baseline"),
        "results": results,
    }
    rpath.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return payload


if __name__ == "__main__":
    import argparse

    from brewbuddy.chat_cli import run_interactive_chat
    from brewbuddy.config import BENCHMARK_PAUSE_S

    parser = argparse.ArgumentParser(description="Daily Brew Brew Buddy — baseline")
    parser.add_argument(
        "--chat",
        action="store_true",
        help="Interactive Q&A mode (does not write results_baseline.json)",
    )
    args = parser.parse_args()

    if args.chat:
        run_interactive_chat(mode="baseline", answer_fn=answer)
    else:
        out = run_baseline(pause_s=BENCHMARK_PAUSE_S)
        print("done:", len(out["results"]), "questions")
        print("wrote:", RESULTS_BASELINE_PATH.relative_to(ROOT_DIR))
