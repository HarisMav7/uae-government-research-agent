"""Evidence sufficiency tests. No Groq, no model downloads, no 27-way experiment."""

from __future__ import annotations

import unittest
from datetime import datetime, timezone

from uae_government_research_agent.chunking.chunk import Chunk
from uae_government_research_agent.embeddings.providers import MiniLMEmbeddingProvider
from uae_government_research_agent.embeddings.types import EmbeddedChunk
from uae_government_research_agent.evidence import Evidence, EvidenceCollection, collect_evidence
from uae_government_research_agent.planner.plan import ResearchPlan
from uae_government_research_agent.retrieval.retriever import Retriever
from uae_government_research_agent.strategy import create_retrieval_plan
from uae_government_research_agent.sufficiency import assess_sufficiency
from uae_government_research_agent.vectorstore import FaissVectorStore

ACCESS = datetime(2026, 8, 22, 12, 0, tzinfo=timezone.utc)
URL = (
    "https://u.ae/en/information-and-services/visa-and-emirates-id/"
    "Types-of-visas/Visit-visa"
)
REQ_DOCS = "documents required for a UAE visit visa"
REQ_STAY = "permitted stay duration for a UAE visit visa"
DOCS_TEXT = "Official sources list documents required for a UAE visit visa including a passport copy."
STAY_TEXT = "The permitted stay duration for a UAE visit visa is 30 or 60 days."
ASTRONOMY = "Unrelated astronomy observations of distant stars and galaxies."
DIM = 4
NEAR = (1.0, 0.0, 0.0, 0.0)
MID = (0.6, 0.8, 0.0, 0.0)
FAR = (0.0, 0.0, 1.0, 0.0)


def _chunk(chunk_id: str, text: str) -> Chunk:
    return Chunk(
        chunk_id=chunk_id,
        text=text,
        source="The Official Platform of the UAE Government",
        title="Visit visa",
        url=URL,
        section="Visit visa",
        access_time=ACCESS,
        source_document_id="Visit-visa",
        strategy="section",
    )


def _evidence(
    chunk_id: str,
    text: str,
    requirement: str,
    *,
    score: float = 0.99,
    rank: int = 1,
) -> Evidence:
    chunk = _chunk(chunk_id, text)
    return Evidence(
        document_id=chunk.source_document_id,
        chunk_id=chunk.chunk_id,
        source_url=chunk.url,
        title=chunk.title,
        text=chunk.text,
        score=score,
        rank=rank,
        evidence_requirement=requirement,
        chunk=chunk,
    )


def _plan(requirements: list[str]) -> ResearchPlan:
    return ResearchPlan(
        objective="Establish official UAE visit visa documents and stay duration.",
        evidence_requirements=requirements,
        retrieval_strategy="vector",
    )


def _collection(*items: Evidence) -> EvidenceCollection:
    return EvidenceCollection(objective="Establish official facts.", items=items)


class MapBackend:
    def __init__(self, mapping: dict[str, list[float]], dimension: int = DIM) -> None:
        self.mapping = mapping
        self.dimension = dimension

    def encode(self, texts: list[str]) -> list[list[float]]:
        return [list(self.mapping[text]) for text in texts]


class SufficiencyUnitTests(unittest.TestCase):
    def test_all_requirements_satisfied(self) -> None:
        result = assess_sufficiency(
            _plan([REQ_DOCS, REQ_STAY]),
            _collection(
                _evidence("docs", DOCS_TEXT, REQ_DOCS),
                _evidence("stay", STAY_TEXT, REQ_STAY),
            ),
        )
        self.assertTrue(result.sufficient)
        self.assertEqual(result.satisfied_requirements, (REQ_DOCS, REQ_STAY))
        self.assertEqual(result.unsatisfied_requirements, ())
        self.assertEqual(result.missing_evidence_requirements, ())
        self.assertEqual(result.supporting_evidence_ids, ("docs", "stay"))
        self.assertIn("satisfied", result.reason.lower())

    def test_partially_satisfied_requirements(self) -> None:
        result = assess_sufficiency(
            _plan([REQ_DOCS, REQ_STAY]),
            _collection(_evidence("docs", DOCS_TEXT, REQ_DOCS)),
        )
        self.assertFalse(result.sufficient)
        self.assertEqual(result.satisfied_requirements, (REQ_DOCS,))
        self.assertEqual(result.unsatisfied_requirements, (REQ_STAY,))
        self.assertEqual(result.missing_evidence_requirements, (REQ_STAY,))
        self.assertEqual(result.supporting_evidence_ids, ("docs",))

    def test_missing_evidence(self) -> None:
        result = assess_sufficiency(_plan([REQ_DOCS]), _collection())
        self.assertFalse(result.sufficient)
        self.assertEqual(result.satisfied_requirements, ())
        self.assertEqual(result.unsatisfied_requirements, (REQ_DOCS,))
        self.assertEqual(result.missing_evidence_requirements, (REQ_DOCS,))
        self.assertEqual(result.supporting_evidence_ids, ())
        self.assertIn("No evidence was collected", result.reason)

    def test_unrelated_high_score_evidence_does_not_count(self) -> None:
        result = assess_sufficiency(
            _plan([REQ_DOCS]),
            _collection(_evidence("astro", ASTRONOMY, REQ_DOCS, score=0.999, rank=1)),
        )
        self.assertFalse(result.sufficient)
        self.assertEqual(result.unsatisfied_requirements, (REQ_DOCS,))
        self.assertEqual(result.missing_evidence_requirements, ())
        self.assertEqual(result.supporting_evidence_ids, ())
        self.assertIn("does not support", result.reason)

    def test_empty_evidence(self) -> None:
        result = assess_sufficiency(
            _plan([REQ_DOCS, REQ_STAY]),
            EvidenceCollection(objective="empty", items=()),
        )
        self.assertFalse(result.sufficient)
        self.assertEqual(result.missing_evidence_requirements, (REQ_DOCS, REQ_STAY))
        self.assertFalse(result.sufficient)


class PipelineIntegrationTests(unittest.TestCase):
    def test_plan_strategy_collection_sufficiency(self) -> None:
        plan = _plan([REQ_DOCS, REQ_STAY])
        retrieval_plan = create_retrieval_plan(plan)
        store = FaissVectorStore(DIM)
        store.add(
            [
                EmbeddedChunk(
                    chunk=_chunk("docs", DOCS_TEXT),
                    vector=NEAR,
                    model_id="fake-test-model",
                    normalized=True,
                ),
                EmbeddedChunk(
                    chunk=_chunk("stay", STAY_TEXT),
                    vector=MID,
                    model_id="fake-test-model",
                    normalized=True,
                ),
                EmbeddedChunk(
                    chunk=_chunk("astro", ASTRONOMY),
                    vector=FAR,
                    model_id="fake-test-model",
                    normalized=True,
                ),
            ]
        )
        retriever = Retriever(
            store,
            MiniLMEmbeddingProvider(
                backend=MapBackend({REQ_DOCS: list(NEAR), REQ_STAY: list(MID)})
            ),
        )
        collection = collect_evidence(retriever, retrieval_plan)
        result = assess_sufficiency(plan, collection)
        self.assertTrue(result.sufficient)
        self.assertEqual(set(result.satisfied_requirements), {REQ_DOCS, REQ_STAY})
        self.assertIn("docs", result.supporting_evidence_ids)
        self.assertIn("stay", result.supporting_evidence_ids)
        self.assertNotIn("astro", result.supporting_evidence_ids)


if __name__ == "__main__":
    unittest.main()
