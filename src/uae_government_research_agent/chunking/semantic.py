"""Replaceable semantic-boundary detection for semantic chunking.

This module does not call an embedding provider. A later experiment can
supply a detector that uses embeddings without changing the chunker.
"""

from __future__ import annotations

from typing import Protocol


class SemanticBoundaryDetector(Protocol):
    def split(self, sentences: list[str]) -> list[list[str]]:
        """Group sentences into semantically coherent runs."""


class LexicalOverlapBoundaryDetector:
    """Default detector: start a new group when adjacent word overlap is low."""

    def __init__(self, *, min_overlap: float = 0.12, max_sentences: int = 8) -> None:
        self.min_overlap = min_overlap
        self.max_sentences = max_sentences

    def split(self, sentences: list[str]) -> list[list[str]]:
        if not sentences:
            return []
        groups: list[list[str]] = [[sentences[0]]]
        for sentence in sentences[1:]:
            current = groups[-1]
            overlap = _jaccard(_words(current[-1]), _words(sentence))
            if overlap < self.min_overlap or len(current) >= self.max_sentences:
                groups.append([sentence])
            else:
                current.append(sentence)
        return groups


def _words(text: str) -> set[str]:
    words: set[str] = set()
    for token in text.split():
        cleaned = token.strip(".,:;()[]\"'").lower()
        if cleaned:
            words.add(cleaned)
    return words


def _jaccard(left: set[str], right: set[str]) -> float:
    if not left or not right:
        return 0.0
    return len(left & right) / len(left | right)
