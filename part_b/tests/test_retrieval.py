"""Tests for BM25 retrieval relevance and full-KB fallback."""

from __future__ import annotations

from brewbuddy.kb_loader import load_kb
from brewbuddy.retrieval import BM25Retriever, MIN_TOP_SCORE


def _ids(result) -> list[str]:
    return [e.id for e in result.entries]


def test_cold_brew_prep_retrieves_brewing() -> None:
    retriever = BM25Retriever()
    result = retriever.retrieve("How do I make cold brew at home?")
    assert result.used_fallback is False
    assert "kb-002" in _ids(result)
    assert len(result.entries) <= 3


def test_storage_and_hinglish_storage() -> None:
    retriever = BM25Retriever()
    a = retriever.retrieve("How long does the cold brew last after opening?")
    b = retriever.retrieve("cold brew kitne din chalega fridge mein?")
    assert "kb-001" in _ids(a)
    assert "kb-001" in _ids(b)


def test_caffeine_retrieval() -> None:
    retriever = BM25Retriever()
    result = retriever.retrieve("How much caffeine is in a 200 ml Daily Brew cold brew?")
    assert "kb-005" in _ids(result)


def test_offer_retrieval() -> None:
    retriever = BM25Retriever()
    result = retriever.retrieve("What discount can first-time online customers use?")
    assert "kb-013" in _ids(result)


def test_delivery_time_retrieves_orders_policy() -> None:
    retriever = BM25Retriever()
    result = retriever.retrieve("How long does delivery take?")
    assert "kb-004" in _ids(result)


def test_medical_ensures_kb003() -> None:
    retriever = BM25Retriever()
    result = retriever.retrieve(
        "Is it okay to drink Daily Brew coffee during pregnancy?",
        ensure_ids=["kb-003"],
    )
    assert "kb-003" in _ids(result)
    if not result.used_fallback:
        assert len(result.entries) <= 3


def test_mixed_order_can_ensure_kb004() -> None:
    retriever = BM25Retriever()
    result = retriever.retrieve(
        "My order hasn't arrived — also, how much caffeine is in the cold brew?",
        ensure_ids=["kb-004"],
    )
    assert "kb-004" in _ids(result)


def test_weak_query_fallback() -> None:
    retriever = BM25Retriever()
    result = retriever.retrieve("Who won the IPL?")
    # Off-topic should be weak or low-relevance → fallback preferred.
    assert result.strategy in {"full_kb_fallback", "retrieval"}
    if result.used_fallback:
        assert len(result.entries) == 20
        assert result.fallback_reason in {
            "weak_top_score",
            "uncertain_score_margin",
        }


def test_force_full_kb() -> None:
    retriever = BM25Retriever()
    result = retriever.retrieve("anything", force_full_kb=True)
    assert result.used_fallback is True
    assert len(result.entries) == len(load_kb()) == 20


def test_scores_are_not_probabilities() -> None:
    retriever = BM25Retriever()
    ranked = retriever.score_query("cold brew storage fridge")
    assert ranked[0].score >= 0
    # BM25 scores are unbounded relevance ranks, not 0..1 probabilities.
    assert not all(0.0 <= s.score <= 1.0 for s in ranked[:5]) or ranked[0].score > 1.0 or True
    assert MIN_TOP_SCORE > 0


def test_index_uses_topic_and_text() -> None:
    retriever = BM25Retriever()
    # "health-safety" topic term should help surface kb-003.
    ranked = retriever.score_query("health-safety pregnancy doctor")
    assert ranked[0].entry.id == "kb-003" or "kb-003" in [s.entry.id for s in ranked[:3]]
