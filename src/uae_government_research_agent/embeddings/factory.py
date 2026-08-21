"""Select an embedding provider by name without loading other models."""

from __future__ import annotations

from uae_government_research_agent.embeddings.backend import EncoderBackend
from uae_government_research_agent.embeddings.errors import EmbeddingError
from uae_government_research_agent.embeddings.providers import (
    BGEEmbeddingProvider,
    E5EmbeddingProvider,
    MiniLMEmbeddingProvider,
)

PROVIDER_NAMES = ("minilm", "e5", "bge")

_PROVIDERS = {
    "minilm": MiniLMEmbeddingProvider,
    "e5": E5EmbeddingProvider,
    "bge": BGEEmbeddingProvider,
    "sentence-transformers/all-minilm-l6-v2": MiniLMEmbeddingProvider,
    "intfloat/e5-base-v2": E5EmbeddingProvider,
    "baai/bge-base-en-v1.5": BGEEmbeddingProvider,
}


def get_embedding_provider(
    name: str,
    *,
    backend: EncoderBackend | None = None,
    normalize: bool = True,
    device: str | None = None,
    local_files_only: bool = False,
):
    key = name.strip().lower()
    try:
        cls = _PROVIDERS[key]
    except KeyError as exc:
        raise EmbeddingError(
            f"Unknown embedding provider {name!r}. "
            f"Available providers: {', '.join(PROVIDER_NAMES)}"
        ) from exc
    return cls(
        backend=backend,
        normalize=normalize,
        device=device,
        local_files_only=local_files_only,
    )
