"""Offline smoke checks for baseline wiring (no live API)."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import baseline
from brewbuddy.kb_loader import format_entries, load_kb
from brewbuddy.llm_service import LLMService
from brewbuddy.prompts import BASELINE_SYSTEM_PROMPT


def test_baseline_uses_shared_formatter_for_full_kb() -> None:
    kb_text = baseline.load_kb_text()
    expected = format_entries(load_kb())
    assert kb_text == expected
    assert kb_text.count("[kb-") == 20


def test_baseline_system_prompt_matches_pdf_template() -> None:
    assert "Answer ONLY using the knowledge base below" in BASELINE_SYSTEM_PROMPT
    assert "Never give medical advice" in BASELINE_SYSTEM_PROMPT
    assert "{kb}" in BASELINE_SYSTEM_PROMPT
    assert baseline.SYSTEM_PROMPT is BASELINE_SYSTEM_PROMPT or baseline.SYSTEM_PROMPT == BASELINE_SYSTEM_PROMPT


def test_answer_records_metrics_from_service() -> None:
    fake = MagicMock()
    fake.complete.return_value = SimpleNamespace(
        answer="Mix 1:8 and steep 12–16 hours.",
        input_tokens=500,
        output_tokens=40,
        cached_tokens=None,
        finish_reason="stop",
        truncated=False,
        llm_calls=1,
        retry_attempts=0,
        status="ok",
        error=None,
        model="openai/gpt-oss-20b",
        raw_usage={"prompt_tokens": 500, "completion_tokens": 40},
    )
    result = baseline.answer("How do I make cold brew at home?", service=fake)
    assert result["status"] == "ok"
    assert result["input_tokens"] == 500
    assert result["output_tokens"] == 40
    assert result["llm_calls"] == 1
    assert result["strategy"] == "full_kb"
    assert "steep" in result["answer"]
    # Full KB must be in the system message sent to the service.
    system_arg = fake.complete.call_args.args[0]
    assert "[kb-001]" in system_arg and "[kb-020]" in system_arg
