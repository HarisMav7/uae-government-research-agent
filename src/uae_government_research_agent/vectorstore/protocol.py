"""Replaceable vector-store contract. FAISS is the current backend."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

from uae_government_research_agent.embeddings.types import EmbeddedChunk
from uae_government_research_agent.vectorstore.hits import VectorHit


class VectorStore(Protocol):
    def add(self, items: list[EmbeddedChunk]) -> None: ...

    def search(self, query_vector: list[float] | tuple[float, ...], k: int) -> list[VectorHit]: ...

    def count(self) -> int: ...

    @property
    def dimension(self) -> int: ...

    def save(self, directory: Path) -> None: ...
