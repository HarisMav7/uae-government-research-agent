"""Chunker contract and shared helpers for building chunks."""

from __future__ import annotations

from typing import Protocol

from uae_government_research_agent.chunking.chunk import Chunk
from uae_government_research_agent.ingestion.document import CleanDocument


class Chunker(Protocol):
    """All strategies return the same ``Chunk`` structure."""

    name: str

    def chunk(
        self,
        document: CleanDocument,
        *,
        html: str | None = None,
    ) -> list[Chunk]:
        ...
