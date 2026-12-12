"""Hinglish phrase normalization for retrieval — no LLM translation.

Preserves the original customer question for the LLM call; normalized text is
used only for BM25 / intent support features.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from brewbuddy.text_utils import fold_unicode, normalize_whitespace

# Longer phrases first so multi-word forms win over fragments.
HINGLISH_PHRASE_MAP: list[tuple[str, str]] = [
    ("kitne din", "how many days"),
    ("kitna din", "how many days"),
    ("chalega", "last"),
    ("kaise banaye", "how to make"),
    ("kaise banaen", "how to make"),
    ("kaise banaya", "how to make"),
    ("ghar par", "at home"),
    ("ghar pe", "at home"),
    ("kab aayega", "when will arrive"),
    ("kab aayegi", "when will arrive"),
    ("nahi aaya", "has not arrived"),
    ("nahi aayi", "has not arrived"),
    ("nahin aaya", "has not arrived"),
    ("caffeine kitna", "how much caffeine"),
    ("kitna caffeine", "how much caffeine"),
    ("fridge mein", "in the fridge"),
    ("fridge me", "in the fridge"),
    ("mera order", "my order"),
    ("order kab", "order when"),
]


@dataclass(frozen=True)
class NormalizedQuestion:
    original: str
    normalized: str
    replacements: tuple[str, ...]


def normalize_hinglish(question: str) -> NormalizedQuestion:
    """Replace known Hinglish phrases with English retrieval-friendly terms."""
    original = normalize_whitespace(question)
    text = fold_unicode(original)
    applied: list[str] = []

    for src, dst in sorted(HINGLISH_PHRASE_MAP, key=lambda p: len(p[0]), reverse=True):
        pattern = re.compile(
            r"(?<![a-z0-9])" + re.escape(src).replace(r"\ ", r"\s+") + r"(?![a-z0-9])"
        )
        if pattern.search(text):
            text = pattern.sub(dst, text)
            applied.append(f"{src} -> {dst}")

    return NormalizedQuestion(
        original=original,
        normalized=normalize_whitespace(text),
        replacements=tuple(applied),
    )
