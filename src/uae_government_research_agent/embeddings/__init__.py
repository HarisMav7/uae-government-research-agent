"""Local embedding providers for the retrieval layer."""

from uae_government_research_agent.embeddings.chunks import embed_chunks
from uae_government_research_agent.embeddings.errors import EmbeddingError
from uae_government_research_agent.embeddings.factory import (
    PROVIDER_NAMES,
    get_embedding_provider,
)
from uae_government_research_agent.embeddings.providers import (
    BGE_MODEL_ID,
    E5_MODEL_ID,
    MINILM_MODEL_ID,
    BGEEmbeddingProvider,
    E5EmbeddingProvider,
    MiniLMEmbeddingProvider,
)
from uae_government_research_agent.embeddings.types import EmbeddedChunk

__all__ = [
    "BGE_MODEL_ID",
    "E5_MODEL_ID",
    "MINILM_MODEL_ID",
    "PROVIDER_NAMES",
    "BGEEmbeddingProvider",
    "E5EmbeddingProvider",
    "EmbeddedChunk",
    "EmbeddingError",
    "MiniLMEmbeddingProvider",
    "embed_chunks",
    "get_embedding_provider",
]
