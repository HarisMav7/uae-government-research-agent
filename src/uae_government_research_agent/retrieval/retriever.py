"""Retrieval: query → embedding provider → vector store → ranked evidence."""

from __future__ import annotations

from uae_government_research_agent.embeddings.providers import BaseEmbeddingProvider
from uae_government_research_agent.retrieval.errors import RetrievalError
from uae_government_research_agent.retrieval.evidence import RetrievedEvidence
from uae_government_research_agent.vectorstore.protocol import VectorStore


class Retriever:
    def __init__(
        self,
        store: VectorStore,
        provider: BaseEmbeddingProvider,
    ) -> None:
        self._store = store
        self._provider = provider

    def retrieve(self, query: str, k: int = 5) -> list[RetrievedEvidence]:
        if k < 1:
            raise RetrievalError("k must be >= 1.")
        try:
            vector = self._provider.embed_query(query)
        except Exception as exc:
            raise RetrievalError("Query embedding failed.") from exc
        if len(vector) != self._store.dimension:
            raise RetrievalError(
                f"Query embedding dimension {len(vector)} does not match "
                f"store dimension {self._store.dimension}."
            )
        hits = self._store.search(vector, k)
        return [
            RetrievedEvidence(chunk=hit.chunk, score=hit.score, rank=index)
            for index, hit in enumerate(hits, start=1)
        ]
