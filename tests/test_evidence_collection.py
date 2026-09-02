"""Evidence collection tests. Fake retrieval only; no Groq or model downloads."""

from __future__ import annotations

import unittest
from datetime import datetime, timezone

from uae_government_research_agent.chunking.chunk import Chunk
from uae_government_research_agent.embeddings.providers import MiniLMEmbeddingProvider
from uae_government_research_agent.embeddings.types import EmbeddedChunk
from uae_government_research_agent.evidence import (
    EvidenceCollectionError,
    collect_evidence,
    to_evidence,
)
from uae_government_research_agent.planner.plan import ResearchPlan
from uae_government_research_agent.retrieval.evidence import RetrievedEvidence
from uae_government_research_agent.retrieval.retriever import Retriever
from uae_government_research_agent.strategy import create_retrieval_plan
from uae_government_research_agent.vectorstore import FaissVectorStore

ACCESS = datetime(2026, 8, 22, 12, 0, tzinfo=timezone.utc)
URL = (
    "https://u.ae/en/information-and-services/visa-and-emirates-id/"
    "Types-of-visas/Visit-visa"
)
TITLE = "Visit visa | The Official Platform of the UAE Government"
DOCUMENT_ID = "Visit-visa"
SOURCE_TEXT = "A coloured photo. A copy of the applicant’s passport."
DIM = 4
NEAR = (1.0, 0.0, 0.0, 0.0)
FAR = (0.0, 0.0, 1.0, 0.0)
MID = (0.6, 0.8, 0.0, 0.0)


def _chunk(chunk_id: str, text: str) -> Chunk:
    return Chunk(
        chunk_id=chunk_id,
        text=text,
        source="The Official Platform of the UAE Government",
        title=TITLE,
        url=URL,
        section="Required documents",
        access_time=ACCESS,
        source_document_id=DOCUMENT_ID,
        strategy="section",
    )


class MapBackend:
    def __init__(self, mapping: dict[str, list[float]], dimension: int = DIM) -> None:
        self.mapping = mapping
        self.dimension = dimension

    def encode(self, texts: list[str]) -> list[list[float]]:
        return [list(self.mapping[text]) for text in texts]


class EvidenceCreationTests(unittest.TestCase):
    def test_to_evidence_preserves_text_score_rank_and_requirement(self) -> None:
        chunk = _chunk("Visit-visa::section::0001", SOURCE_TEXT)
        hit = RetrievedEvidence(chunk=chunk, score=0.91, rank=2)
        requirement = "Whether official sources list documents for a UAE visit visa"
        item = to_evidence(hit, requirement)
        self.assertEqual(item.text, SOURCE_TEXT)
        self.assertIs(item.text, chunk.text)
        self.assertEqual(item.score, 0.91)
        self.assertEqual(item.rank, 2)
        self.assertEqual(item.evidence_requirement, requirement)
        self.assertIs(item.chunk, chunk)

    def test_to_evidence_preserves_provenance(self) -> None:
        chunk = _chunk("Visit-visa::section::0001", SOURCE_TEXT)
        item = to_evidence(RetrievedEvidence(chunk=chunk, score=0.5, rank=1), "Documents")
        self.assertEqual(item.document_id, DOCUMENT_ID)
        self.assertEqual(item.chunk_id, "Visit-visa::section::0001")
        self.assertEqual(item.source_url, URL)
        self.assertEqual(item.title, TITLE)

    def test_empty_requirement_is_rejected(self) -> None:
        hit = RetrievedEvidence(chunk=_chunk("id", SOURCE_TEXT), score=0.1, rank=1)
        with self.assertRaises(EvidenceCollectionError):
            to_evidence(hit, "  ")


class CollectionTests(unittest.TestCase):
    def test_collect_associates_hits_with_each_requirement(self) -> None:
        documents = "official visit visa documents"
        stay = "permitted stay duration is published"
        req_docs = "Whether official sources list documents associated with a UAE visit visa"
        req_stay = "Permitted stay duration published for a UAE visit visa"
        plan = create_retrieval_plan(
            ResearchPlan(
                objective="Establish official visit visa documents and stay duration.",
                evidence_requirements=[req_docs, req_stay],
                retrieval_strategy="vector",
            )
        )
        store = FaissVectorStore(DIM)
        store.add(
            [
                EmbeddedChunk(
                    chunk=_chunk("docs", documents),
                    vector=NEAR,
                    model_id="fake-test-model",
                    normalized=True,
                ),
                EmbeddedChunk(
                    chunk=_chunk("stay", stay),
                    vector=MID,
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
            MiniLMEmbeddingProvider(
                backend=MapBackend({req_docs: list(NEAR), req_stay: list(MID)})
            ),
        )
        collection = collect_evidence(retriever, plan)
        self.assertEqual(collection.objective, plan.objective)
        self.assertGreaterEqual(len(collection.items), 2)
        by_requirement = {}
        for item in collection.items:
            by_requirement.setdefault(item.evidence_requirement, []).append(item)
        self.assertIn(req_docs, by_requirement)
        self.assertIn(req_stay, by_requirement)
        self.assertEqual(by_requirement[req_docs][0].chunk_id, "docs")
        self.assertEqual(by_requirement[req_docs][0].text, documents)
        self.assertEqual(by_requirement[req_stay][0].chunk_id, "stay")
        self.assertEqual(by_requirement[req_stay][0].rank, 1)
        self.assertGreaterEqual(by_requirement[req_docs][0].score, by_requirement[req_docs][-1].score)


if __name__ == "__main__":
    unittest.main()
