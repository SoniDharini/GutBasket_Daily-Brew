"""Tests for the optimized assistant pipeline (mocked LLM)."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

from brewbuddy.improved import answer_improved
from brewbuddy.intent_classifier import ORDER_STATUS_RESPONSE
from brewbuddy.kb_loader import format_entries, load_kb
from brewbuddy.prompts import BASELINE_SYSTEM_PROMPT, OPTIMIZED_SYSTEM_PROMPT
from brewbuddy.retrieval import BM25Retriever


def _ok_llm(answer: str = "Mock answer", prompt_tokens: int = 200, completion_tokens: int = 30):
    svc = MagicMock()
    svc.complete.return_value = SimpleNamespace(
        answer=answer,
        input_tokens=prompt_tokens,
        output_tokens=completion_tokens,
        cached_tokens=None,
        finish_reason="stop",
        truncated=False,
        llm_calls=1,
        retry_attempts=0,
        status="ok",
        error=None,
        model="openai/gpt-oss-20b",
        raw_usage={"prompt_tokens": prompt_tokens, "completion_tokens": completion_tokens},
    )
    return svc


def test_order_status_zero_llm_tokens() -> None:
    svc = _ok_llm()
    result = answer_improved("Where is my order?", service=svc, retriever=BM25Retriever())
    assert result["strategy"] == "rule_based"
    assert result["llm_calls"] == 0
    assert result["input_tokens"] == 0
    assert result["output_tokens"] == 0
    assert result["answer"] == ORDER_STATUS_RESPONSE
    svc.complete.assert_not_called()


def test_angry_order_status_shortcut() -> None:
    svc = _ok_llm()
    result = answer_improved(
        "My order still hasn't arrived and I'm really frustrated!",
        service=svc,
        retriever=BM25Retriever(),
    )
    assert result["strategy"] == "rule_based"
    assert result["llm_calls"] == 0
    svc.complete.assert_not_called()


def test_delivery_false_positive_uses_llm() -> None:
    svc = _ok_llm("Delivery takes 3–7 business days.")
    result = answer_improved(
        "How long does delivery take?",
        service=svc,
        retriever=BM25Retriever(),
    )
    assert result["strategy"] in {"retrieval", "full_kb_fallback"}
    assert result["llm_calls"] == 1
    svc.complete.assert_called_once()
    system_arg = svc.complete.call_args.args[0]
    user_arg = svc.complete.call_args.args[1]
    assert user_arg == "How long does delivery take?"
    assert "kb-004" in system_arg or result["fallback_used"]


def test_medical_uses_llm_with_kb003() -> None:
    svc = _ok_llm("Please consult your doctor.")
    result = answer_improved(
        "Is it okay to drink Daily Brew coffee during pregnancy?",
        service=svc,
        retriever=BM25Retriever(),
    )
    assert result["strategy"] != "rule_based"
    assert result["llm_calls"] == 1
    assert "kb-003" in result["retrieved_ids"]
    system_arg = svc.complete.call_args.args[0]
    assert "kb-003" in system_arg


def test_medical_priority_blocks_order_shortcut() -> None:
    svc = _ok_llm("Consult your doctor.")
    result = answer_improved(
        "My order is late and I'm pregnant — is cold brew safe?",
        service=svc,
        retriever=BM25Retriever(),
    )
    assert result["strategy"] != "rule_based"
    assert result["llm_calls"] == 1
    assert "kb-003" in result["retrieved_ids"]


def test_mixed_intent_uses_llm_and_kb004() -> None:
    svc = _ok_llm("Please share order number. Cold brew has about 150 mg.")
    result = answer_improved(
        "My order hasn't arrived — also, how much caffeine is in the cold brew?",
        service=svc,
        retriever=BM25Retriever(),
    )
    assert result["strategy"] != "rule_based"
    assert result["llm_calls"] == 1
    assert "kb-004" in result["retrieved_ids"]


def test_preserves_original_question_not_hinglish_rewrite() -> None:
    svc = _ok_llm("Finish within 7 days.")
    q = "cold brew kitne din chalega fridge mein?"
    result = answer_improved(q, service=svc, retriever=BM25Retriever())
    user_arg = svc.complete.call_args.args[1]
    assert user_arg == q
    assert result["hinglish_normalized"] != q
    assert "how many days" in result["hinglish_normalized"]


def test_empty_question_error() -> None:
    result = answer_improved("   ", service=_ok_llm(), retriever=BM25Retriever())
    assert result["status"] == "error"
    assert result["llm_calls"] == 0


def test_optimized_prompt_differs_from_baseline_and_is_compact() -> None:
    assert OPTIMIZED_SYSTEM_PROMPT != BASELINE_SYSTEM_PROMPT
    assert "instruction overrides" in OPTIMIZED_SYSTEM_PROMPT.lower() or "Ignore" in OPTIMIZED_SYSTEM_PROMPT
    assert "Never invent" in OPTIMIZED_SYSTEM_PROMPT
    assert "medical advice" in OPTIMIZED_SYSTEM_PROMPT.lower()
    # Instruction block itself should stay compact (KB body dominates tokens).
    assert len(OPTIMIZED_SYSTEM_PROMPT) < 600


def test_shared_formatter_used_for_retrieved_entries() -> None:
    svc = _ok_llm()
    retriever = BM25Retriever()
    answer_improved("How do I make cold brew at home?", service=svc, retriever=retriever)
    system_arg = svc.complete.call_args.args[0]
    # Same formatter as baseline would use for those entries.
    # Ensure not raw JSON.
    assert '"topic"' not in system_arg
    assert "[kb-" in system_arg
