"""Lightweight text helpers shared by Hinglish normalization and BM25."""

from __future__ import annotations

import re
import unicodedata

_TOKEN_RE = re.compile(r"[a-z0-9]+", re.IGNORECASE)


def normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip())


def fold_unicode(text: str) -> str:
    """NFKC fold and lowercase for stable matching."""
    return unicodedata.normalize("NFKC", text or "").lower()


def tokenize(text: str) -> list[str]:
    """Simple alphanumeric tokenizer used for BM25 and overlap checks."""
    return _TOKEN_RE.findall(fold_unicode(text))


def contains_phrase(text: str, phrase: str) -> bool:
    """Whole-phrase check on folded text with flexible whitespace."""
    hay = fold_unicode(normalize_whitespace(text))
    needle = fold_unicode(normalize_whitespace(phrase))
    if not needle:
        return False
    pattern = r"(?<![a-z0-9])" + re.escape(needle).replace(r"\ ", r"\s+") + r"(?![a-z0-9])"
    return re.search(pattern, hay) is not None
