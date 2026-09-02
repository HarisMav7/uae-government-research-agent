"""Structured answer produced from collected evidence."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class GroundedStatement:
    """One claim in the answer, bound to collected evidence identifiers."""

    text: str
    evidence_ids: tuple[str, ...]


@dataclass(frozen=True)
class SynthesizedAnswer:
    """Grounded answer plus identifiers for later citation validation."""

    answer: str
    statements: tuple[GroundedStatement, ...]
    cited_evidence_ids: tuple[str, ...]
    cited_source_urls: tuple[str, ...]
