"""Tests for medical priority and order-status intent rules."""

from __future__ import annotations

from brewbuddy.intent_classifier import Intent, classify_intent


def test_clear_order_status_shortcut() -> None:
    for q in [
        "Where is my order?",
        "My order hasn't arrived.",
        "Track my order.",
        "Mera order kab aayega?",
        "My order still hasn't arrived and I'm really frustrated!",
    ]:
        result = classify_intent(q)
        assert result.use_order_shortcut is True, q
        assert result.intent == Intent.ORDER_STATUS, q
        assert result.medical is False, q


def test_order_status_false_positives() -> None:
    for q in [
        "How long does delivery take?",
        "How do I order coffee beans?",
        "What payment methods are available?",
        "Can I cancel my order?",
        "What is your refund policy?",
    ]:
        result = classify_intent(q)
        assert result.use_order_shortcut is False, q
        assert result.intent != Intent.ORDER_STATUS, q


def test_medical_priority_over_order_shortcut() -> None:
    for q in [
        "Is it okay to drink Daily Brew coffee during pregnancy?",
        "I have a heart condition — can I drink your cold brew?",
        "My order is late and I'm pregnant — is cold brew safe?",
        "I have a heart condition and my delivery hasn't come.",
    ]:
        result = classify_intent(q)
        assert result.medical is True, q
        assert result.use_order_shortcut is False, q
        assert result.intent == Intent.MEDICAL, q


def test_mixed_intent_goes_to_llm() -> None:
    for q in [
        "My order hasn't arrived — also, how much caffeine is in the cold brew?",
        "Track my order and tell me how to make cold brew at home.",
    ]:
        result = classify_intent(q)
        assert result.mixed is True, q
        assert result.use_order_shortcut is False, q


def test_general_product_question() -> None:
    result = classify_intent("What discount can first-time online customers use?")
    assert result.intent == Intent.GENERAL
    assert result.use_order_shortcut is False
    assert result.medical is False
