"""Select query-relevant passages from official page text. No embeddings."""

from __future__ import annotations


def select_passages(text: str, query: str, k: int) -> tuple[str, ...]:
    """Return up to ``k`` paragraphs, preferring lexical overlap with ``query``."""
    paragraphs = [line.strip() for line in text.splitlines() if line.strip()]
    if not paragraphs:
        compact = " ".join(text.split())
        return (compact,) if compact else ()
    if k < 1:
        k = 1
    query_terms = _terms(query)
    ranked = sorted(
        paragraphs,
        key=lambda paragraph: (_overlap(paragraph, query_terms), len(paragraph)),
        reverse=True,
    )
    if query_terms and _overlap(ranked[0], query_terms) == 0:
        return (text,) if k == 1 else (text, *ranked[: k - 1])
    return tuple(ranked[:k])


def _terms(text: str) -> frozenset[str]:
    return frozenset(token for token in text.lower().split() if len(token) >= 3)


def _overlap(paragraph: str, query_terms: frozenset[str]) -> int:
    if not query_terms:
        return 0
    return len(query_terms & _terms(paragraph))
