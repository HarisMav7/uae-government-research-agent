"""Encoder backends. Sentence-Transformers is loaded only on first encode."""

from __future__ import annotations

from typing import Protocol

from uae_government_research_agent.embeddings.device import select_device
from uae_government_research_agent.embeddings.errors import EmbeddingError


class EncoderBackend(Protocol):
    dimension: int

    def encode(self, texts: list[str]) -> list[list[float]]:
        ...


class SentenceTransformerBackend:
    """Loads one local SentenceTransformer model on first use."""

    def __init__(
        self,
        model_id: str,
        *,
        dimension: int,
        device: str | None = None,
        local_files_only: bool = False,
    ) -> None:
        self.model_id = model_id
        self.dimension = dimension
        self.device = device or select_device()
        self.local_files_only = local_files_only
        self._model = None

    def encode(self, texts: list[str]) -> list[list[float]]:
        model = self._load()
        vectors = model.encode(
            texts,
            batch_size=32,
            convert_to_numpy=True,
            show_progress_bar=False,
            normalize_embeddings=False,
        )
        return [row.tolist() for row in vectors]

    def _load(self):
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer
            except ImportError as exc:
                raise EmbeddingError(
                    "sentence-transformers is required for local embedding models."
                ) from exc
            self._model = SentenceTransformer(
                self.model_id,
                device=self.device,
                local_files_only=self.local_files_only,
            )
        return self._model
