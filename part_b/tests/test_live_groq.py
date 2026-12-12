"""Live Groq integration tests.

Enabled only when RUN_LIVE_TESTS=1 to avoid accidental API spend.
"""

from __future__ import annotations

import os

import pytest

from brewbuddy.kb_loader import format_entries, load_kb
from brewbuddy.llm_service import LLMService
from brewbuddy.prompts import BASELINE_SYSTEM_PROMPT

pytestmark = pytest.mark.live


def _live_enabled() -> bool:
    return os.getenv("RUN_LIVE_TESTS", "").strip() == "1"


@pytest.fixture(autouse=True)
def require_live() -> None:
    if not _live_enabled():
        pytest.skip("Set RUN_LIVE_TESTS=1 to enable live Groq tests.")


def test_live_baseline_one_question() -> None:
    entries = load_kb()
    system = BASELINE_SYSTEM_PROMPT.format(kb=format_entries(entries))
    question = "How do I make cold brew at home?"

    svc = LLMService()
    result = svc.complete(system, question)

    assert result.status in {"ok", "truncated", "missing_usage"}
    assert result.llm_calls >= 1
    assert result.answer, f"Empty answer; status={result.status} error={result.error}"
    assert "steep" in result.answer.lower() or "12" in result.answer or "coffee" in result.answer.lower()
    # Provider-reported tokens preferred; allow missing_usage to surface honestly.
    if result.status != "missing_usage":
        assert result.input_tokens is not None and result.input_tokens > 0
        assert result.output_tokens is not None and result.output_tokens > 0
    print(
        f"\nLIVE OK status={result.status} in={result.input_tokens} "
        f"out={result.output_tokens} latency={result.latency_s}s "
        f"finish={result.finish_reason}"
    )
