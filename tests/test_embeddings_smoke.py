"""Optional local-model smoke tests.

Skipped by default unless all three models are already in the Hugging Face
cache. Never downloads models. Not required for the normal unit suite.
"""

from __future__ import annotations

import math
import unittest
from pathlib import Path

from uae_government_research_agent.embeddings.providers import (
    BGE_DIMENSION,
    BGE_MODEL_ID,
    E5_DIMENSION,
    E5_MODEL_ID,
    MINILM_DIMENSION,
    MINILM_MODEL_ID,
    BGEEmbeddingProvider,
    E5EmbeddingProvider,
    MiniLMEmbeddingProvider,
)


def _cached(repo_id: str) -> bool:
    cache_root = Path.home() / ".cache" / "huggingface" / "hub"
    folder = "models--" + repo_id.replace("/", "--")
    path = cache_root / folder
    return path.is_dir() and any(path.rglob("config.json"))


_MODELS_CACHED = all(
    _cached(repo)
    for repo in (MINILM_MODEL_ID, E5_MODEL_ID, BGE_MODEL_ID)
)


@unittest.skipUnless(
    _MODELS_CACHED,
    "local Hugging Face cache does not contain MiniLM, E5, and BGE",
)
class LocalEmbeddingSmokeTests(unittest.TestCase):
    def test_all_three_models_encode_locally(self) -> None:
        cases = (
            (MiniLMEmbeddingProvider, MINILM_DIMENSION),
            (E5EmbeddingProvider, E5_DIMENSION),
            (BGEEmbeddingProvider, BGE_DIMENSION),
        )
        documents = ["Visit visa page one.", "Visit visa page two."]
        for cls, dimension in cases:
            with self.subTest(model=cls.model_id):
                provider = cls()
                self.assertEqual(provider.dimension, dimension)
                batch = provider.embed_documents(documents)
                query = provider.embed_query("What documents are required?")
                self.assertEqual(len(batch), 2)
                self.assertEqual(len(batch[0]), dimension)
                self.assertEqual(len(query), dimension)
                for vector in (*batch, query):
                    norm = math.sqrt(sum(value * value for value in vector))
                    self.assertAlmostEqual(norm, 1.0, places=5)


if __name__ == "__main__":
    unittest.main()
