"""Conservative lexical support: retrieval score is not proof."""

from __future__ import annotations

import re

from uae_government_research_agent.evaluation.matching import normalize_text

_STOPWORDS = frozenset(
    {
        "a",
        "an",
        "the",
        "and",
        "or",
        "of",
        "for",
        "to",
        "in",
        "on",
        "at",
        "is",
        "are",
        "was",
        "be",
        "by",
        "with",
        "from",
        "that",
        "this",
        "any",
        "whether",
        "what",
        "how",
        "who",
        "must",
        "may",
        "can",
        "should",
        "about",
        "those",
        "these",
        "their",
        "them",
        "into",
    }
)
_TOKEN = re.compile(r"[a-z0-9]+")
_MIN_OVERLAP = 2
_MIN_RATIO = 0.5


def content_terms(text: str) -> frozenset[str]:
    tokens = _TOKEN.findall(normalize_text(text))
    return frozenset(token for token in tokens if len(token) >= 3 and token not in _STOPWORDS)


def text_supports_requirement(text: str, requirement: str) -> bool:
    """True only when the passage shares substantial requirement content terms."""
    needed = content_terms(requirement)
    if not needed:
        return False
    overlap = needed & content_terms(text)
    if not overlap:
        return False
    if len(needed) == 1:
        return True
    return len(overlap) >= _MIN_OVERLAP and (len(overlap) / len(needed)) >= _MIN_RATIO
