"""Structured evidence collected from retrieval hits."""

from __future__ import annotations

from dataclasses import dataclass

from uae_government_research_agent.chunking.chunk import Chunk


@dataclass(frozen=True)
class Evidence:
    """One retrieved passage tied to a planner evidence requirement."""

    document_id: str
    chunk_id: str
    source_url: str
    title: str | None
    text: str
    score: float
    rank: int
    evidence_requirement: str
    chunk: Chunk
    retrieval_method: str = "vector"
    metadata: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class EvidenceCollection:
    """All evidence gathered for a retrieval plan."""

    objective: str
    items: tuple[Evidence, ...]
