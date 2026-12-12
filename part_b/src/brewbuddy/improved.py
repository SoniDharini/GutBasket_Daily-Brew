"""Optimized Brew Buddy pipeline.

Pipeline:
  validate → normalize → medical check → order-status check → Hinglish normalize
  → BM25 retrieval (or full-KB fallback) → shared context format → Groq → metrics

Clear standalone order-status requests bypass the LLM (zero tokens / zero calls).
Medical intent always uses the LLM with kb-003 included when possible.
"""

from __future__ import annotations

import time
from typing import Any, Optional

from brewbuddy.hinglish import normalize_hinglish
from brewbuddy.intent_classifier import ORDER_STATUS_RESPONSE, classify_intent
from brewbuddy.kb_loader import format_entries
from brewbuddy.llm_service import LLMService, get_llm_service
from brewbuddy.prompts import OPTIMIZED_SYSTEM_PROMPT
from brewbuddy.retrieval import BM25Retriever, get_retriever
from brewbuddy.text_utils import normalize_whitespace


def validate_question(question: str) -> tuple[bool, str]:
    """Reject empty / whitespace-only questions."""
    cleaned = normalize_whitespace(question)
    if not cleaned:
        return False, "Question is empty."
    return True, cleaned


def answer_improved(
    question: str,
    *,
    service: LLMService | None = None,
    retriever: BM25Retriever | None = None,
) -> dict[str, Any]:
    """Answer one question with BM25 retrieval and order-status shortcuts."""
    start = time.perf_counter()
    svc = service or get_llm_service()
    index = retriever or get_retriever()

    ok, cleaned_or_error = validate_question(question)
    if not ok:
        return {
            "question": question,
            "answer": "",
            "input_tokens": 0,
            "output_tokens": 0,
            "cached_tokens": None,
            "latency_s": round(time.perf_counter() - start, 4),
            "strategy": "error",
            "retrieved_ids": [],
            "relevance_scores": {},
            "fallback_used": False,
            "fallback_reason": None,
            "llm_calls": 0,
            "retry_attempts": 0,
            "finish_reason": None,
            "truncated": False,
            "status": "error",
            "error": cleaned_or_error,
            "model": "",
            "intent": None,
            "hinglish_normalized": None,
            "raw_usage": {},
        }

    cleaned = cleaned_or_error
    hinglish = normalize_hinglish(cleaned)
    intent = classify_intent(cleaned)

    # --- Rule-based order-status shortcut (no LLM) ---
    if intent.use_order_shortcut:
        return {
            "question": cleaned,
            "answer": ORDER_STATUS_RESPONSE,
            "input_tokens": 0,
            "output_tokens": 0,
            "cached_tokens": None,
            "latency_s": round(time.perf_counter() - start, 4),
            "strategy": "rule_based",
            "retrieved_ids": [],
            "relevance_scores": {},
            "fallback_used": False,
            "fallback_reason": None,
            "llm_calls": 0,
            "retry_attempts": 0,
            "finish_reason": None,
            "truncated": False,
            "status": "ok",
            "error": None,
            "model": "",
            "intent": intent.intent.value,
            "intent_reasons": list(intent.reasons),
            "hinglish_normalized": hinglish.normalized,
            "raw_usage": {},
        }

    # --- Retrieval (+ medical / mixed ensure_ids) ---
    ensure_ids: list[str] = []
    if intent.medical:
        ensure_ids.append("kb-003")
    if intent.mixed or (intent.order_status and not intent.use_order_shortcut):
        ensure_ids.append("kb-004")

    retrieval = index.retrieve(cleaned, ensure_ids=ensure_ids)
    kb_text = format_entries(retrieval.entries)
    system = OPTIMIZED_SYSTEM_PROMPT.format(kb=kb_text)

    # Preserve the original customer question for the LLM (not the Hinglish rewrite).
    result = svc.complete(system, cleaned)

    top_scores = {
        s.entry.id: round(s.score, 4)
        for s in retrieval.scored[:5]
    }
    strategy = (
        "full_kb_fallback" if retrieval.used_fallback else "retrieval"
    )

    status = result.status
    latency = round(time.perf_counter() - start, 4)

    return {
        "question": cleaned,
        "answer": result.answer,
        "input_tokens": result.input_tokens if result.input_tokens is not None else None,
        "output_tokens": result.output_tokens if result.output_tokens is not None else None,
        "cached_tokens": result.cached_tokens,
        "latency_s": latency,
        "strategy": strategy,
        "retrieved_ids": [e.id for e in retrieval.entries]
        if not retrieval.used_fallback
        else [e.id for e in retrieval.entries],
        "relevance_scores": top_scores,
        "fallback_used": retrieval.used_fallback,
        "fallback_reason": retrieval.fallback_reason,
        "llm_calls": result.llm_calls,
        "retry_attempts": result.retry_attempts,
        "finish_reason": result.finish_reason,
        "truncated": result.truncated,
        "status": status,
        "error": result.error,
        "model": result.model,
        "intent": intent.intent.value,
        "intent_reasons": list(intent.reasons),
        "hinglish_normalized": hinglish.normalized,
        "raw_usage": result.raw_usage,
    }
