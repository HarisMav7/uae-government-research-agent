"""Attach embeddings to chunks without copying metadata into the vector."""

from __future__ import annotations

from uae_government_research_agent.chunking.chunk import Chunk
from uae_government_research_agent.embeddings.providers import BaseEmbeddingProvider
from uae_government_research_agent.embeddings.types import EmbeddedChunk


def embed_chunks(
    chunks: list[Chunk],
    provider: BaseEmbeddingProvider,
) -> list[EmbeddedChunk]:
    if not chunks:
        return []
    vectors = provider.embed_documents([chunk.text for chunk in chunks])
    return [
        EmbeddedChunk(
            chunk=chunk,
            vector=tuple(vector),
            model_id=provider.model_id,
            normalized=provider.normalize,
        )
        for chunk, vector in zip(chunks, vectors, strict=True)
    ]
