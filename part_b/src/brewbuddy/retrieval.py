"""BM25 retrieval over the knowledge base with documented full-KB fallback.

BM25 scores are relevance ranks, not calibrated confidence probabilities.
Weak or uncertain retrieval triggers a full-KB fallback instead of forcing
irrelevant matches.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Sequence

from rank_bm25 import BM25Okapi

from brewbuddy.hinglish import normalize_hinglish
from brewbuddy.kb_loader import KBEntry, load_kb
from brewbuddy.text_utils import tokenize

# Tuned on eval/dev_questions.txt (not solely the frozen eval set).
DEFAULT_TOP_K = 3
# Absolute floor: below this, top hit is too weak to trust alone.
MIN_TOP_SCORE = 1.0
# Relative floor: top score must beat the mean of remaining scores by this ratio
# when the corpus returns many near-ties (guards uncertain matches).
MIN_SCORE_MARGIN_RATIO = 1.15


@dataclass(frozen=True)
class ScoredEntry:
    entry: KBEntry
    score: float


@dataclass(frozen=True)
class RetrievalResult:
    strategy: str  # retrieval | full_kb_fallback
    entries: tuple[KBEntry, ...]
    scored: tuple[ScoredEntry, ...]
    used_fallback: bool
    fallback_reason: Optional[str]
    query_used: str


class BM25Retriever:
    """Build BM25 once from topic + text; retrieve up to top_k entries."""

    def __init__(self, entries: Sequence[KBEntry] | None = None) -> None:
        self.entries: list[KBEntry] = list(entries) if entries is not None else load_kb()
        self._corpus_tokens = [
            tokenize(f"{e.topic} {e.text}") for e in self.entries
        ]
        self._bm25 = BM25Okapi(self._corpus_tokens)
        self._by_id = {e.id: e for e in self.entries}

    def score_query(self, query: str) -> list[ScoredEntry]:
        tokens = tokenize(query)
        if not tokens:
            return [ScoredEntry(entry=e, score=0.0) for e in self.entries]
        scores = self._bm25.get_scores(tokens)
        ranked = sorted(
            (
                ScoredEntry(entry=entry, score=float(score))
                for entry, score in zip(self.entries, scores)
            ),
            key=lambda s: s.score,
            reverse=True,
        )
        return ranked

    def retrieve(
        self,
        question: str,
        *,
        top_k: int = DEFAULT_TOP_K,
        ensure_ids: Sequence[str] | None = None,
        force_full_kb: bool = False,
    ) -> RetrievalResult:
        """Retrieve relevant KB entries or fall back to the full KB.

        ensure_ids: entry IDs that must appear when possible (e.g. kb-003 medical).
        If required IDs cannot fit with enough other context, use full-KB fallback.
        """
        normalized = normalize_hinglish(question).normalized
        ranked = self.score_query(normalized)
        ensure_ids = tuple(ensure_ids or ())

        if force_full_kb:
            return RetrievalResult(
                strategy="full_kb_fallback",
                entries=tuple(self.entries),
                scored=tuple(ranked),
                used_fallback=True,
                fallback_reason="forced",
                query_used=normalized,
            )

        top = ranked[: max(top_k, 1)]
        top_score = top[0].score if top else 0.0
        weak = top_score < MIN_TOP_SCORE

        # Near-tie / uncertain: top not clearly better than the next band.
        uncertain = False
        if len(ranked) > top_k and top_score > 0:
            rest_mean = sum(s.score for s in ranked[top_k : top_k + 5]) / min(
                5, max(1, len(ranked) - top_k)
            )
            if rest_mean > 0 and top_score < rest_mean * MIN_SCORE_MARGIN_RATIO:
                uncertain = True

        if weak or uncertain:
            reason = "weak_top_score" if weak else "uncertain_score_margin"
            return RetrievalResult(
                strategy="full_kb_fallback",
                entries=tuple(self.entries),
                scored=tuple(ranked),
                used_fallback=True,
                fallback_reason=reason,
                query_used=normalized,
            )

        selected: list[KBEntry] = [s.entry for s in top]
        selected_ids = {e.id for e in selected}

        missing_required = [eid for eid in ensure_ids if eid not in selected_ids]
        if missing_required:
            # Try to swap in required IDs within the top_k budget.
            for eid in missing_required:
                entry = self._by_id.get(eid)
                if entry is None:
                    continue
                if len(selected) < top_k:
                    selected.append(entry)
                    selected_ids.add(eid)
                else:
                    # Replace the lowest-scoring non-required slot.
                    replace_at = None
                    for i in range(len(selected) - 1, -1, -1):
                        if selected[i].id not in ensure_ids:
                            replace_at = i
                            break
                    if replace_at is None:
                        # Cannot include required ID without dropping another required.
                        return RetrievalResult(
                            strategy="full_kb_fallback",
                            entries=tuple(self.entries),
                            scored=tuple(ranked),
                            used_fallback=True,
                            fallback_reason="required_id_not_fittable",
                            query_used=normalized,
                        )
                    selected[replace_at] = entry
                    selected_ids = {e.id for e in selected}

            still_missing = [eid for eid in ensure_ids if eid not in selected_ids]
            if still_missing:
                return RetrievalResult(
                    strategy="full_kb_fallback",
                    entries=tuple(self.entries),
                    scored=tuple(ranked),
                    used_fallback=True,
                    fallback_reason="required_id_missing",
                    query_used=normalized,
                )

        # Preserve deterministic order by original KB order for formatting stability.
        order_index = {e.id: i for i, e in enumerate(self.entries)}
        selected_sorted = tuple(sorted(selected, key=lambda e: order_index[e.id]))

        return RetrievalResult(
            strategy="retrieval",
            entries=selected_sorted,
            scored=tuple(ranked),
            used_fallback=False,
            fallback_reason=None,
            query_used=normalized,
        )


_default_retriever: BM25Retriever | None = None


def get_retriever() -> BM25Retriever:
    global _default_retriever
    if _default_retriever is None:
        _default_retriever = BM25Retriever()
    return _default_retriever
