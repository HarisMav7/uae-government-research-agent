"""Retrieval strategy tests. No Groq, no model downloads, no 27-way experiment."""

from __future__ import annotations

import unittest
from datetime import datetime, timezone

from uae_government_research_agent.chunking.chunk import Chunk
from uae_government_research_agent.embeddings.providers import MiniLMEmbeddingProvider
from uae_government_research_agent.embeddings.types import EmbeddedChunk
from uae_government_research_agent.planner.plan import ResearchPlan
from uae_government_research_agent.retrieval import RetrievedEvidence, Retriever
from uae_government_research_agent.strategy import (
    DEFAULT_CHUNKING_STRATEGY,
    DEFAULT_EMBEDDING_PROVIDER,
    DEFAULT_K,
    DEFAULT_RETRIEVAL_METHOD,
    RetrievalConfiguration,
    StrategyError,
    create_retrieval_plan,
    execute_instruction,
    execute_retrieval_plan,
)
from uae_government_research_agent.vectorstore import FaissVectorStore

ACCESS = datetime(2026, 8, 22, 12, 0, tzinfo=timezone.utc)
DIM = 4
NEAR = (1.0, 0.0, 0.0, 0.0)
FAR = (0.0, 0.0, 1.0, 0.0)
QUERY = (1.0, 0.0, 0.0, 0.0)


def _plan(
    *,
    requirements: list[str] | None = None,
    retrieval_strategy: str = "keyword search of unofficial blogs",
) -> ResearchPlan:
    if requirements is None:
        requirements = [
            "Whether official sources list documents associated with a UAE visit visa",
            "Any published conditions attached to those documents",
        ]
    return ResearchPlan(
        objective="Establish official UAE visit visa document requirements.",
        evidence_requirements=requirements,
        retrieval_strategy=retrieval_strategy,
    )


class MapBackend:
    def __init__(self, mapping: dict[str, list[float]], dimension: int = DIM) -> None:
        self.mapping = mapping
        self.dimension = dimension

    def encode(self, texts: list[str]) -> list[list[float]]:
        return [list(self.mapping[text]) for text in texts]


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
        strategy="section",
    )


class CompilerTests(unittest.TestCase):
    def test_one_instruction_per_evidence_requirement(self) -> None:
        retrieval_plan = create_retrieval_plan(_plan())
        self.assertEqual(len(retrieval_plan.instructions), 2)
        self.assertEqual(
            [item.evidence_requirement for item in retrieval_plan.instructions],
            _plan().evidence_requirements,
        )
        self.assertEqual(
            [item.query for item in retrieval_plan.instructions],
            _plan().evidence_requirements,
        )
        self.assertEqual(retrieval_plan.objective, _plan().objective)

    def test_uses_measured_section_bge_vector_configuration(self) -> None:
        retrieval_plan = create_retrieval_plan(_plan())
        config = retrieval_plan.configuration
        self.assertEqual(config.method, DEFAULT_RETRIEVAL_METHOD)
        self.assertEqual(config.chunking_strategy, DEFAULT_CHUNKING_STRATEGY)
        self.assertEqual(config.embedding_provider, DEFAULT_EMBEDDING_PROVIDER)
        self.assertEqual(config.k, DEFAULT_K)
        self.assertEqual(DEFAULT_CHUNKING_STRATEGY, "section")
        self.assertEqual(DEFAULT_EMBEDDING_PROVIDER, "bge")
        self.assertEqual(DEFAULT_K, 5)
        for instruction in retrieval_plan.instructions:
            self.assertEqual(instruction.configuration, config)

    def test_planner_strategy_text_does_not_select_the_configuration(self) -> None:
        first = create_retrieval_plan(
            _plan(retrieval_strategy="keyword search of unofficial blogs")
        )
        second = create_retrieval_plan(
            _plan(retrieval_strategy="semantic vector retrieval over official sources")
        )
        self.assertEqual(first.configuration, second.configuration)
        self.assertEqual(first.planner_retrieval_strategy, "keyword search of unofficial blogs")
        self.assertEqual(
            second.planner_retrieval_strategy,
            "semantic vector retrieval over official sources",
        )

    def test_same_plan_is_deterministic(self) -> None:
        plan = _plan()
        self.assertEqual(create_retrieval_plan(plan), create_retrieval_plan(plan))

    def test_empty_requirements_are_rejected(self) -> None:
        with self.assertRaises(StrategyError):
            create_retrieval_plan(_plan(requirements=[]))
        with self.assertRaises(StrategyError):
            create_retrieval_plan(_plan(requirements=["   "]))

    def test_unknown_configuration_is_rejected(self) -> None:
        with self.assertRaises(StrategyError):
            create_retrieval_plan(
                _plan(),
                configuration=RetrievalConfiguration(
                    method="vector",
                    chunking_strategy="not-a-strategy",
                    embedding_provider="bge",
                    k=5,
                ),
            )


class ExecuteTests(unittest.TestCase):
    def test_execute_uses_existing_retriever(self) -> None:
        requirement = "Whether official sources list documents associated with a UAE visit visa"
        retrieval_plan = create_retrieval_plan(_plan(requirements=[requirement]))
        store = FaissVectorStore(DIM)
        store.add(
            [
                EmbeddedChunk(
                    chunk=_chunk("near", "official visit visa documents"),
                    vector=NEAR,
                    model_id="fake-test-model",
                    normalized=True,
                ),
                EmbeddedChunk(
                    chunk=_chunk("far", "unrelated astronomy"),
                    vector=FAR,
                    model_id="fake-test-model",
                    normalized=True,
                ),
            ]
        )
        retriever = Retriever(
            store,
            MiniLMEmbeddingProvider(backend=MapBackend({requirement: list(QUERY)})),
        )
        hits = execute_instruction(retriever, retrieval_plan.instructions[0])
        self.assertEqual(len(hits), DEFAULT_K if store.count() >= DEFAULT_K else store.count())
        self.assertIsInstance(hits[0], RetrievedEvidence)
        self.assertEqual(hits[0].chunk.chunk_id, "near")
        grouped = execute_retrieval_plan(retriever, retrieval_plan)
        self.assertEqual(len(grouped), 1)
        self.assertEqual(grouped[0][0], retrieval_plan.instructions[0])
        self.assertEqual(grouped[0][1][0].chunk.chunk_id, "near")


if __name__ == "__main__":
    unittest.main()
