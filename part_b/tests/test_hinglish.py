"""Tests for Hinglish phrase normalization."""

from __future__ import annotations

from brewbuddy.hinglish import normalize_hinglish


def test_kitne_din_chalega_fridge() -> None:
    result = normalize_hinglish("cold brew kitne din chalega fridge mein?")
    assert "how many days" in result.normalized
    assert "last" in result.normalized
    assert "in the fridge" in result.normalized
    assert result.original.startswith("cold brew")


def test_kaise_banaye_ghar_par() -> None:
    result = normalize_hinglish("ghar par cold brew kaise banaye?")
    assert "at home" in result.normalized
    assert "how to make" in result.normalized


def test_kab_aayega_nahi_aaya() -> None:
    a = normalize_hinglish("Mera order kab aayega?")
    assert "my order" in a.normalized
    assert "when will arrive" in a.normalized

    b = normalize_hinglish("order nahi aaya")
    assert "has not arrived" in b.normalized


def test_caffeine_kitna() -> None:
    result = normalize_hinglish("caffeine kitna hai cold brew mein?")
    assert "how much caffeine" in result.normalized


def test_original_question_preserved() -> None:
    q = "ghar par cold brew kaise banaye?"
    result = normalize_hinglish(q)
    assert result.original == q
    assert result.normalized != result.original


def test_english_passthrough() -> None:
    q = "How do I make cold brew at home?"
    result = normalize_hinglish(q)
    assert "cold brew" in result.normalized
    assert result.replacements == ()
