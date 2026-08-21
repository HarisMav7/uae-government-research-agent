"""FAISS store and retrieval tests. Fake vectors only; no model or API calls."""

from __future__ import annotations

import unittest
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from uae_government_research_agent.chunking.chunk import Chunk
from uae_government_research_agent.embeddings.providers import MiniLMEmbeddingProvider
from uae_government_research_agent.embeddings.types import EmbeddedChunk
from uae_government_research_agent.retrieval import RetrievalError, RetrievedEvidence, Retriever
from uae_government_research_agent.vectorstore import FaissVectorStore, VectorStoreError

ACCESS = datetime(2026, 8, 19, 16, 20, 55, tzinfo=timezone.utc)
DIM = 4
MODEL_ID = "fake-test-model"


def _chunk(chunk_id: str, text: str) -> Chunk:
    return Chunk(
        chunk_id=chunk_id,
        text=text,
        source="The Official Platform of the UAE Government",
        title="Visit visa",
        url="https://u.ae/en/information-and-services/visa-and-emirates-id/Types-of-visas/Visit-visa",
        section="Visit visa",
        access_time=ACCESS,
        source_document_id="Visit-visa",
        strategy="paragraph",
    )


def _item(chunk_id: str, text: str, vector: tuple[float, ...]) -> EmbeddedChunk:
    return EmbeddedChunk(
        chunk=_chunk(chunk_id, text),
        vector=vector,
        model_id=MODEL_ID,
        normalized=True,
    )


class MapBackend:
    def __init__(self, mapping: dict[str, list[float]], dimension: int = DIM) -> None:
        self.mapping = mapping
        self.dimension = dimension

    def encode(self, texts: list[str]) -> list[list[float]]:
        return [list(self.mapping[text]) for text in texts]


NEAR = (1.0, 0.0, 0.0, 0.0)
MID = (0.6, 0.8, 0.0, 0.0)
FAR = (0.0, 0.0, 1.0, 0.0)
QUERY = (1.0, 0.0, 0.0, 0.0)


class FaissStoreTests(unittest.TestCase):
    def test_add_count_and_dimension(self) -> None:
        store = FaissVectorStore(DIM)
        self.assertEqual(store.count(), 0)
        self.assertEqual(store.dimension, DIM)
        store.add(
            [
                _item("a", "alpha", NEAR),
                _item("b", "beta", FAR),
            ]
        )
        self.assertEqual(store.count(), 2)

    def test_dimension_mismatch_on_add(self) -> None:
        store = FaissVectorStore(DIM)
        with self.assertRaises(VectorStoreError):
            store.add([_item("a", "alpha", (1.0, 0.0))])

    def test_duplicate_chunk_id_rejected(self) -> None:
        store = FaissVectorStore(DIM)
        store.add([_item("a", "alpha", NEAR)])
        with self.assertRaises(VectorStoreError):
            store.add([_item("a", "alpha again", FAR)])

    def test_topk_orders_by_inner_product(self) -> None:
        store = FaissVectorStore(DIM)
        store.add(
            [
                _item("far", "far text", FAR),
                _item("near", "near text", NEAR),
                _item("mid", "mid text", MID),
            ]
        )
        hits = store.search(QUERY, k=2)
        self.assertEqual(len(hits), 2)
        self.assertEqual(hits[0].chunk.chunk_id, "near")
        self.assertEqual(hits[1].chunk.chunk_id, "mid")
        self.assertGreaterEqual(hits[0].score, hits[1].score)
        self.assertEqual(hits[0].chunk.text, "near text")
        self.assertEqual(hits[0].chunk.source, "The Official Platform of the UAE Government")
        self.assertEqual(hits[0].chunk.section, "Visit visa")

    def test_empty_store_search(self) -> None:
        store = FaissVectorStore(DIM)
        self.assertEqual(store.search(QUERY, k=3), [])

    def test_invalid_k(self) -> None:
        store = FaissVectorStore(DIM)
        store.add([_item("a", "alpha", NEAR)])
        with self.assertRaises(VectorStoreError):
            store.search(QUERY, k=0)

    def test_save_and_load_preserves_metadata_and_hits(self) -> None:
        store = FaissVectorStore(DIM)
        store.add(
            [
                _item("near", "near text", NEAR),
                _item("far", "far text", FAR),
            ]
        )
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "store"
            store.save(path)
            loaded = FaissVectorStore.load(path)
        self.assertEqual(loaded.count(), 2)
        self.assertEqual(loaded.dimension, DIM)
        hits = loaded.search(QUERY, k=1)
        self.assertEqual(hits[0].chunk.chunk_id, "near")
        self.assertEqual(hits[0].chunk.url.endswith("Visit-visa"), True)
        self.assertEqual(hits[0].chunk.access_time, ACCESS)
        self.assertEqual(hits[0].chunk.strategy, "paragraph")


class RetrievalTests(unittest.TestCase):
    def test_retrieve_returns_ranked_evidence(self) -> None:
        store = FaissVectorStore(DIM)
        store.add(
            [
                _item("near", "official visit visa documents", NEAR),
                _item("far", "unrelated astronomy", FAR),
            ]
        )
        backend = MapBackend(
            {
                "What documents are required?": list(QUERY),
            }
        )
        provider = MiniLMEmbeddingProvider(backend=backend)
        retriever = Retriever(store, provider)
        results = retriever.retrieve("What documents are required?", k=2)
        self.assertEqual(len(results), 2)
        self.assertIsInstance(results[0], RetrievedEvidence)
        self.assertEqual([item.rank for item in results], [1, 2])
        self.assertEqual(results[0].chunk.chunk_id, "near")
        self.assertEqual(results[0].chunk.text, "official visit visa documents")
        self.assertGreaterEqual(results[0].score, results[1].score)
        self.assertIs(results[0].chunk, store.search(QUERY, k=1)[0].chunk)

    def test_retrieve_rejects_invalid_k(self) -> None:
        store = FaissVectorStore(DIM)
        provider = MiniLMEmbeddingProvider(
            backend=MapBackend({"q": list(QUERY)})
        )
        with self.assertRaises(RetrievalError):
            Retriever(store, provider).retrieve("q", k=0)

    def test_retrieve_empty_store(self) -> None:
        store = FaissVectorStore(DIM)
        provider = MiniLMEmbeddingProvider(
            backend=MapBackend({"q": list(QUERY)})
        )
        self.assertEqual(Retriever(store, provider).retrieve("q", k=3), [])


if __name__ == "__main__":
    unittest.main()
