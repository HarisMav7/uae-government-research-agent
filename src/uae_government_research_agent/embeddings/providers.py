"""Concrete local embedding providers. Models load only on first encode."""

from __future__ import annotations

from uae_government_research_agent.embeddings.backend import (
    EncoderBackend,
    SentenceTransformerBackend,
)
from uae_government_research_agent.embeddings.errors import EmbeddingError
from uae_government_research_agent.embeddings.normalize import l2_normalize

MINILM_MODEL_ID = "sentence-transformers/all-MiniLM-L6-v2"
E5_MODEL_ID = "intfloat/e5-base-v2"
BGE_MODEL_ID = "BAAI/bge-base-en-v1.5"

MINILM_DIMENSION = 384
E5_DIMENSION = 768
BGE_DIMENSION = 768

E5_QUERY_PREFIX = "query: "
E5_DOCUMENT_PREFIX = "passage: "
BGE_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


class BaseEmbeddingProvider:
    """Shared encode path. Subclasses only change model id, dimension, and prefixes."""

    model_id: str
    dimension: int
    normalize: bool

    def __init__(
        self,
        *,
        backend: EncoderBackend | None = None,
        normalize: bool = True,
        device: str | None = None,
        local_files_only: bool = False,
    ) -> None:
        self.normalize = normalize
        self._backend = backend or SentenceTransformerBackend(
            self.model_id,
            dimension=self.dimension,
            device=device,
            local_files_only=local_files_only,
        )
        if backend is not None:
            self.dimension = backend.dimension

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not isinstance(texts, list):
            raise EmbeddingError("texts must be a list of strings.")
        if not texts:
            return []
        prepared = [self._prepare_document(text) for text in texts]
        return self._encode(prepared)

    def embed_query(self, text: str) -> list[float]:
        query = text.strip() if isinstance(text, str) else ""
        if not query:
            raise EmbeddingError("Query text must not be empty.")
        vectors = self._encode([self._prepare_query(query)])
        return vectors[0]

    def _prepare_document(self, text: str) -> str:
        if not isinstance(text, str):
            raise EmbeddingError("Document text must be a string.")
        return text

    def _prepare_query(self, text: str) -> str:
        return text

    def _encode(self, texts: list[str]) -> list[list[float]]:
        raw = self._backend.encode(texts)
        if len(raw) != len(texts):
            raise EmbeddingError("Embedding backend returned the wrong batch size.")
        vectors: list[list[float]] = []
        for vector in raw:
            if len(vector) != self.dimension:
                raise EmbeddingError(
                    f"Expected dimension {self.dimension}, got {len(vector)}."
                )
            vectors.append(l2_normalize(vector) if self.normalize else list(vector))
        return vectors


class MiniLMEmbeddingProvider(BaseEmbeddingProvider):
    model_id = MINILM_MODEL_ID
    dimension = MINILM_DIMENSION


class E5EmbeddingProvider(BaseEmbeddingProvider):
    model_id = E5_MODEL_ID
    dimension = E5_DIMENSION

    def _prepare_document(self, text: str) -> str:
        if not isinstance(text, str):
            raise EmbeddingError("Document text must be a string.")
        return f"{E5_DOCUMENT_PREFIX}{text}"

    def _prepare_query(self, text: str) -> str:
        return f"{E5_QUERY_PREFIX}{text}"


class BGEEmbeddingProvider(BaseEmbeddingProvider):
    model_id = BGE_MODEL_ID
    dimension = BGE_DIMENSION

    def _prepare_query(self, text: str) -> str:
        return f"{BGE_QUERY_PREFIX}{text}"
