"""A single vector-store hit before retrieval ranking is applied."""

from __future__ import annotations

from dataclasses import dataclass

from uae_government_research_agent.chunking.chunk import Chunk


@dataclass(frozen=True)
class VectorHit:
    vector_id: int
    chunk: Chunk
    score: float
