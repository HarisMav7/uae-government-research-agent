"""Embedding layer unit tests. Uses fake backends; no model downloads."""

from __future__ import annotations

import hashlib
import math
import unittest
from datetime import datetime, timezone

from uae_government_research_agent.chunking.chunk import Chunk
from uae_government_research_agent.embeddings import (
    PROVIDER_NAMES,
    BGEEmbeddingProvider,
    E5EmbeddingProvider,
    EmbeddedChunk,
    EmbeddingError,
    MiniLMEmbeddingProvider,
    embed_chunks,
    get_embedding_provider,
)
from uae_government_research_agent.embeddings.normalize import is_unit_vector
from uae_government_research_agent.embeddings.providers import (
    BGE_MODEL_ID,
    BGE_QUERY_PREFIX,
    E5_DOCUMENT_PREFIX,
    E5_MODEL_ID,
    E5_QUERY_PREFIX,
    MINILM_MODEL_ID,
)


class RecordingBackend:
    def __init__(self, dimension: int = 4) -> None:
        self.dimension = dimension
        self.calls: list[list[str]] = []

    def encode(self, texts: list[str]) -> list[list[float]]:
        self.calls.append(list(texts))
        return [_fake_vector(text, self.dimension) for text in texts]


def _fake_vector(text: str, dimension: int) -> list[float]:
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    values = [digest[i % len(digest)] / 255.0 + 0.01 for i in range(dimension)]
    return values


def _sample_chunk() -> Chunk:
    return Chunk(
        chunk_id="doc::paragraph::0000",
        text="Visit visa documents are published by the UAE government.",
        source="The Official Platform of the UAE Government",
        title="Visit visa",
        url="https://u.ae/en/information-and-services/visa-and-emirates-id/Types-of-visas/Visit-visa",
        section="Visit visa",
        access_time=datetime(2026, 8, 19, 16, 20, 55, tzinfo=timezone.utc),
        source_document_id="Visit-visa",
        strategy="paragraph",
    )


class ProviderInterfaceTests(unittest.TestCase):
    def test_each_provider_exposes_interface(self) -> None:
        backend = RecordingBackend(dimension=4)
        providers = [
            MiniLMEmbeddingProvider(backend=backend),
            E5EmbeddingProvider(backend=RecordingBackend(dimension=4)),
            BGEEmbeddingProvider(backend=RecordingBackend(dimension=4)),
        ]
        for provider in providers:
            with self.subTest(model=provider.model_id):
                self.assertTrue(hasattr(provider, "embed_documents"))
                self.assertTrue(hasattr(provider, "embed_query"))
                self.assertIsInstance(provider.dimension, int)
                self.assertTrue(provider.model_id)

    def test_model_identifiers(self) -> None:
        self.assertEqual(MiniLMEmbeddingProvider.model_id, MINILM_MODEL_ID)
        self.assertEqual(E5EmbeddingProvider.model_id, E5_MODEL_ID)
        self.assertEqual(BGEEmbeddingProvider.model_id, BGE_MODEL_ID)
        self.assertEqual(MiniLMEmbeddingProvider.dimension, 384)
        self.assertEqual(E5EmbeddingProvider.dimension, 768)
        self.assertEqual(BGEEmbeddingProvider.dimension, 768)


class EncodeBehaviorTests(unittest.TestCase):
    def test_empty_document_list(self) -> None:
        provider = MiniLMEmbeddingProvider(backend=RecordingBackend())
        self.assertEqual(provider.embed_documents([]), [])
        self.assertEqual(provider._backend.calls, [])

    def test_single_and_batch_documents(self) -> None:
        backend = RecordingBackend()
        provider = MiniLMEmbeddingProvider(backend=backend)
        one = provider.embed_documents(["one document"])
        self.assertEqual(len(one), 1)
        self.assertEqual(len(one[0]), 4)
        batch = provider.embed_documents(["doc a", "doc b", "doc c"])
        self.assertEqual(len(batch), 3)
        self.assertEqual(backend.calls[-1], ["doc a", "doc b", "doc c"])

    def test_query_embedding(self) -> None:
        provider = MiniLMEmbeddingProvider(backend=RecordingBackend())
        vector = provider.embed_query("What documents are required?")
        self.assertEqual(len(vector), 4)
        self.assertTrue(is_unit_vector(vector))

    def test_empty_query_raises(self) -> None:
        provider = MiniLMEmbeddingProvider(backend=RecordingBackend())
        with self.assertRaises(EmbeddingError):
            provider.embed_query("   ")

    def test_non_list_documents_raise(self) -> None:
        provider = MiniLMEmbeddingProvider(backend=RecordingBackend())
        with self.assertRaises(EmbeddingError):
            provider.embed_documents("not a list")  # type: ignore[arg-type]


class NormalizationTests(unittest.TestCase):
    def test_default_is_normalized(self) -> None:
        provider = MiniLMEmbeddingProvider(backend=RecordingBackend())
        vector = provider.embed_documents(["alpha"])[0]
        self.assertTrue(is_unit_vector(vector))
        self.assertTrue(provider.normalize)

    def test_normalization_can_be_disabled(self) -> None:
        provider = MiniLMEmbeddingProvider(backend=RecordingBackend(), normalize=False)
        vector = provider.embed_documents(["alpha"])[0]
        norm = math.sqrt(sum(v * v for v in vector))
        self.assertNotAlmostEqual(norm, 1.0, places=5)
        self.assertFalse(provider.normalize)

    def test_all_providers_share_default_normalization(self) -> None:
        for cls in (MiniLMEmbeddingProvider, E5EmbeddingProvider, BGEEmbeddingProvider):
            provider = cls(backend=RecordingBackend())
            self.assertTrue(provider.normalize)
            self.assertTrue(is_unit_vector(provider.embed_query("visa")))


class DeterminismTests(unittest.TestCase):
    def test_same_input_same_vector(self) -> None:
        provider = MiniLMEmbeddingProvider(backend=RecordingBackend())
        first = provider.embed_documents(["same text", "other"])
        second = provider.embed_documents(["same text", "other"])
        self.assertEqual(first, second)


class ProviderSelectionTests(unittest.TestCase):
    def test_factory_selects_providers(self) -> None:
        mini = get_embedding_provider("minilm", backend=RecordingBackend())
        e5 = get_embedding_provider("e5", backend=RecordingBackend())
        bge = get_embedding_provider("bge", backend=RecordingBackend())
        self.assertIsInstance(mini, MiniLMEmbeddingProvider)
        self.assertIsInstance(e5, E5EmbeddingProvider)
        self.assertIsInstance(bge, BGEEmbeddingProvider)
        self.assertEqual(PROVIDER_NAMES, ("minilm", "e5", "bge"))

    def test_invalid_provider_raises(self) -> None:
        with self.assertRaises(EmbeddingError) as raised:
            get_embedding_provider("openai")
        self.assertIn("Unknown embedding provider", str(raised.exception))
        self.assertIn("minilm", str(raised.exception))


class E5PrefixTests(unittest.TestCase):
    def test_query_and_document_prefixes_differ(self) -> None:
        backend = RecordingBackend()
        provider = E5EmbeddingProvider(backend=backend)
        provider.embed_documents(["official visit visa page"])
        provider.embed_query("required documents")
        self.assertEqual(backend.calls[0], [f"{E5_DOCUMENT_PREFIX}official visit visa page"])
        self.assertEqual(backend.calls[1], [f"{E5_QUERY_PREFIX}required documents"])
        self.assertNotEqual(backend.calls[0][0], backend.calls[1][0])

    def test_minilm_does_not_add_e5_prefixes(self) -> None:
        backend = RecordingBackend()
        MiniLMEmbeddingProvider(backend=backend).embed_documents(["official visit visa page"])
        MiniLMEmbeddingProvider(backend=backend).embed_query("required documents")
        self.assertEqual(backend.calls[0], ["official visit visa page"])
        self.assertEqual(backend.calls[1], ["required documents"])

    def test_bge_prefixes_query_only(self) -> None:
        backend = RecordingBackend()
        provider = BGEEmbeddingProvider(backend=backend)
        provider.embed_documents(["official visit visa page"])
        provider.embed_query("required documents")
        self.assertEqual(backend.calls[0], ["official visit visa page"])
        self.assertEqual(backend.calls[1], [f"{BGE_QUERY_PREFIX}required documents"])


class ProvenanceTests(unittest.TestCase):
    def test_embed_chunks_keeps_chunk_metadata(self) -> None:
        chunk = _sample_chunk()
        provider = MiniLMEmbeddingProvider(backend=RecordingBackend())
        embedded = embed_chunks([chunk], provider)
        self.assertEqual(len(embedded), 1)
        item = embedded[0]
        self.assertIsInstance(item, EmbeddedChunk)
        self.assertIs(item.chunk, chunk)
        self.assertEqual(item.chunk.chunk_id, chunk.chunk_id)
        self.assertEqual(item.chunk.source_document_id, chunk.source_document_id)
        self.assertEqual(item.chunk.strategy, chunk.strategy)
        self.assertEqual(item.chunk.source, chunk.source)
        self.assertEqual(item.chunk.url, chunk.url)
        self.assertEqual(item.chunk.title, chunk.title)
        self.assertEqual(item.chunk.section, chunk.section)
        self.assertEqual(item.chunk.access_time, chunk.access_time)
        self.assertEqual(item.model_id, MINILM_MODEL_ID)
        self.assertTrue(item.normalized)
        self.assertEqual(len(item.vector), 4)

    def test_embed_chunks_empty(self) -> None:
        provider = MiniLMEmbeddingProvider(backend=RecordingBackend())
        self.assertEqual(embed_chunks([], provider), [])


if __name__ == "__main__":
    unittest.main()
