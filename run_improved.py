"""Run the optimized Brew Buddy assistant over the evaluation questions."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from brewbuddy.config import (
    BENCHMARK_PAUSE_S,
    QUESTIONS_PATH,
    RESULTS_IMPROVED_PATH,
    ROOT_DIR,
)
from brewbuddy.improved import answer_improved
from brewbuddy.llm_service import get_llm_service
from brewbuddy.metrics import build_benchmark_metadata
from brewbuddy.retrieval import get_retriever


def load_questions(path: Path) -> list[str]:
    return [
        q.strip()
        for q in path.read_text(encoding="utf-8").splitlines()
        if q.strip() and not q.strip().startswith("#")
    ]


def run_improved(
    questions_path: Path | None = None,
    results_path: Path | None = None,
    *,
    pause_s: float = 0.0,
) -> dict[str, Any]:
    """Run optimized assistant. Between-question pauses are not timed."""
    qpath = questions_path or QUESTIONS_PATH
    rpath = results_path or RESULTS_IMPROVED_PATH
    questions = load_questions(qpath)

    service = get_llm_service()
    retriever = get_retriever()
    results: list[dict[str, Any]] = []

    for i, question in enumerate(questions):
        print(f"[{i + 1}/{len(questions)}] {question[:60]}...", flush=True)
        row = answer_improved(question, service=service, retriever=retriever)
        results.append(row)
        print(
            f"  status={row['status']} strategy={row['strategy']} "
            f"in={row['input_tokens']} out={row['output_tokens']} "
            f"latency={row['latency_s']}s llm_calls={row['llm_calls']}",
            flush=True,
        )
        if pause_s > 0 and i < len(questions) - 1:
            time.sleep(pause_s)

    payload = {
        "metadata": build_benchmark_metadata(version="optimized"),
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

    parser = argparse.ArgumentParser(description="Daily Brew Brew Buddy — optimized")
    parser.add_argument(
        "--chat",
        action="store_true",
        help="Interactive Q&A mode (does not write results_improved.json)",
    )
    args = parser.parse_args()

    if args.chat:
        service = get_llm_service()
        retriever = get_retriever()

        def _answer(question: str) -> dict[str, Any]:
            return answer_improved(question, service=service, retriever=retriever)

        run_interactive_chat(mode="optimized", answer_fn=_answer)
    else:
        out = run_improved(pause_s=BENCHMARK_PAUSE_S)
        print("done:", len(out["results"]), "questions")
        print("wrote:", RESULTS_IMPROVED_PATH.relative_to(ROOT_DIR))
