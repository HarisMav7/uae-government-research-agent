"""FAISS IndexFlatIP store. Cosine similarity = inner product on L2-normalized vectors."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import faiss
import numpy as np

from uae_government_research_agent.chunking.chunk import Chunk
from uae_government_research_agent.embeddings.normalize import l2_normalize
from uae_government_research_agent.embeddings.types import EmbeddedChunk
from uae_government_research_agent.vectorstore.errors import VectorStoreError
from uae_government_research_agent.vectorstore.hits import VectorHit

_INDEX_FILE = "index.faiss"
_META_FILE = "meta.json"


class FaissVectorStore:
    """In-memory FAISS index plus an id→chunk map. Save/load writes both."""

    def __init__(self, dimension: int) -> None:
        if dimension <= 0:
            raise VectorStoreError("dimension must be positive.")
        self._dimension = dimension
        self._index = faiss.IndexFlatIP(dimension)
        self._chunks: list[Chunk] = []
        self._ids: dict[str, int] = {}

    @property
    def dimension(self) -> int:
        return self._dimension

    def count(self) -> int:
        return int(self._index.ntotal)

    def add(self, items: list[EmbeddedChunk]) -> None:
        if not items:
            return
        matrix: list[list[float]] = []
        new_chunks: list[Chunk] = []
        for item in items:
            if len(item.vector) != self._dimension:
                raise VectorStoreError(
                    f"Expected dimension {self._dimension}, got {len(item.vector)} "
                    f"for chunk {item.chunk.chunk_id}."
                )
            if item.chunk.chunk_id in self._ids:
                raise VectorStoreError(
                    f"Duplicate chunk_id {item.chunk.chunk_id!r}."
                )
            vector = list(item.vector)
            if not item.normalized:
                vector = l2_normalize(vector)
            matrix.append(vector)
            new_chunks.append(item.chunk)
        array = np.asarray(matrix, dtype=np.float32)
        start = self.count()
        self._index.add(array)
        for offset, chunk in enumerate(new_chunks):
            self._ids[chunk.chunk_id] = start + offset
            self._chunks.append(chunk)

    def search(
        self,
        query_vector: list[float] | tuple[float, ...],
        k: int,
    ) -> list[VectorHit]:
        if k < 1:
            raise VectorStoreError("k must be >= 1.")
        if self.count() == 0:
            return []
        if len(query_vector) != self._dimension:
            raise VectorStoreError(
                f"Query dimension {len(query_vector)} does not match store {self._dimension}."
            )
        query = np.asarray([l2_normalize(list(query_vector))], dtype=np.float32)
        top_k = min(k, self.count())
        scores, ids = self._index.search(query, top_k)
        hits: list[VectorHit] = []
        for score, vector_id in zip(scores[0], ids[0], strict=True):
            if vector_id < 0:
                continue
            hits.append(
                VectorHit(
                    vector_id=int(vector_id),
                    chunk=self._chunks[int(vector_id)],
                    score=float(score),
                )
            )
        return hits

    def save(self, directory: Path) -> None:
        directory.mkdir(parents=True, exist_ok=True)
        faiss.write_index(self._index, str(directory / _INDEX_FILE))
        payload = {
            "dimension": self._dimension,
            "chunks": [_chunk_to_dict(chunk) for chunk in self._chunks],
        }
        (directory / _META_FILE).write_text(
            json.dumps(payload, indent=2),
            encoding="utf-8",
        )

    @classmethod
    def load(cls, directory: Path) -> FaissVectorStore:
        index_path = directory / _INDEX_FILE
        meta_path = directory / _META_FILE
        if not index_path.is_file() or not meta_path.is_file():
            raise VectorStoreError(f"FAISS store files are missing in {directory}.")
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        store = cls(int(meta["dimension"]))
        store._index = faiss.read_index(str(index_path))
        store._chunks = [_chunk_from_dict(item) for item in meta["chunks"]]
        store._ids = {chunk.chunk_id: i for i, chunk in enumerate(store._chunks)}
        if store._index.ntotal != len(store._chunks):
            raise VectorStoreError("FAISS index size does not match saved chunk metadata.")
        if store._index.d != store._dimension:
            raise VectorStoreError("FAISS index dimension does not match saved metadata.")
        return store


def _chunk_to_dict(chunk: Chunk) -> dict[str, object]:
    return {
        "chunk_id": chunk.chunk_id,
        "text": chunk.text,
        "source": chunk.source,
        "title": chunk.title,
        "url": chunk.url,
        "section": chunk.section,
        "access_time": chunk.access_time.isoformat(),
        "source_document_id": chunk.source_document_id,
        "strategy": chunk.strategy,
    }


def _chunk_from_dict(payload: dict[str, object]) -> Chunk:
    access_time = datetime.fromisoformat(str(payload["access_time"]))
    section = payload["section"]
    return Chunk(
        chunk_id=str(payload["chunk_id"]),
        text=str(payload["text"]),
        source=str(payload["source"]),
        title=str(payload["title"]),
        url=str(payload["url"]),
        section=str(section) if section is not None else None,
        access_time=access_time,
        source_document_id=str(payload["source_document_id"]),
        strategy=str(payload["strategy"]),
    )
