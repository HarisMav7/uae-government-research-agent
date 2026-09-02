"""Ranked evidence returned by the retrieval layer."""

from __future__ import annotations

from dataclasses import dataclass

from uae_government_research_agent.chunking.chunk import Chunk


@dataclass(frozen=True)
class RetrievedEvidence:
    chunk: Chunk
    score: float
    rank: int
    metadata: tuple[tuple[str, str], ...] = ()
