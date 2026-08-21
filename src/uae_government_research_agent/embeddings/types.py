"""Shared embedding types. Vectors stay separate from Chunk metadata."""

from __future__ import annotations

from dataclasses import dataclass

from uae_government_research_agent.chunking.chunk import Chunk


@dataclass(frozen=True)
class EmbeddedChunk:
    """A chunk plus its vector. Metadata stays on ``chunk``, not in the vector."""

    chunk: Chunk
    vector: tuple[float, ...]
    model_id: str
    normalized: bool
