"""Additional research loop tests. No Groq, no model downloads, no 27-way experiment."""

from __future__ import annotations

import unittest
from datetime import datetime, timezone

from uae_government_research_agent.chunking.chunk import Chunk
from uae_government_research_agent.embeddings.providers import MiniLMEmbeddingProvider
from uae_government_research_agent.embeddings.types import EmbeddedChunk
from uae_government_research_agent.planner.plan import ResearchPlan
from uae_government_research_agent.research import DEFAULT_MAX_ROUNDS, conduct_research
from uae_government_research_agent.retrieval.evidence import RetrievedEvidence
from uae_government_research_agent.retrieval.retriever import Retriever
from uae_government_research_agent.strategy import create_retrieval_plan
from uae_government_research_agent.vectorstore import FaissVectorStore

ACCESS = datetime(2026, 8, 22, 12, 0, tzinfo=timezone.utc)
URL = (
    "https://u.ae/en/information-and-services/visa-and-emirates-id/"
    "Types-of-visas/Visit-visa"
)
REQ_DOCS = "qualification certificate attested for jobseeker visit visa"
REQ_STAY = "permitted stay duration of ninety days"
DOCS_TEXT = "A jobseeker visit visa requires a qualification certificate attested."
STAY_TEXT = "The permitted stay duration of ninety days may be extended."
DIM = 4
NEAR = (1.0, 0.0, 0.0, 0.0)
MID = (0.6, 0.8, 0.0, 0.0)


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


def _hit(chunk_id: str, text: str, score: float, rank: int) -> RetrievedEvidence:
    return RetrievedEvidence(chunk=_chunk(chunk_id, text), score=score, rank=rank)


def _plan() -> ResearchPlan:
    return ResearchPlan(
        objective="Establish jobseeker documents and stay duration.",
        evidence_requirements=[REQ_DOCS, REQ_STAY],
        retrieval_strategy="vector",
    )


class ScriptedRetriever:
    def __init__(self, scripts: dict[str, list[list[RetrievedEvidence]]]) -> None:
        self.scripts = scripts
        self.indexes = {query: 0 for query in scripts}
        self.calls: list[str] = []

    def retrieve(self, query: str, k: int = 5) -> list[RetrievedEvidence]:
        self.calls.append(query)
        pages = self.scripts.get(query, [[]])
        index = self.indexes.get(query, 0)
        page = pages[index] if index < len(pages) else pages[-1]
        self.indexes[query] = index + 1
        return list(page[:k])


class AdditionalResearchTests(unittest.TestCase):
    def test_first_pass_sufficient_skips_additional_research(self) -> None:
        retriever = ScriptedRetriever(
            {
                REQ_DOCS: [[_hit("docs", DOCS_TEXT, 0.9, 1)]],
                REQ_STAY: [[_hit("stay", STAY_TEXT, 0.9, 1)]],
            }
        )
        run = conduct_research(_plan(), retriever, max_rounds=2)
        self.assertTrue(run.sufficiency.sufficient)
        self.assertEqual(run.rounds, 1)
        self.assertEqual(run.additional_research_rounds, 0)
        self.assertEqual(retriever.calls, [REQ_DOCS, REQ_STAY])

    def test_first_pass_insufficient_triggers_additional_research(self) -> None:
        retriever = ScriptedRetriever(
            {
                REQ_DOCS: [[_hit("docs", DOCS_TEXT, 0.9, 1)]],
                REQ_STAY: [[], [_hit("stay", STAY_TEXT, 0.9, 1)]],
            }
        )
        run = conduct_research(_plan(), retriever, max_rounds=2)
        self.assertGreaterEqual(run.additional_research_rounds, 1)
        self.assertEqual(retriever.calls.count(REQ_STAY), 2)
        self.assertEqual(retriever.calls.count(REQ_DOCS), 1)

    def test_additional_research_satisfies_missing_evidence(self) -> None:
        retriever = ScriptedRetriever(
            {
                REQ_DOCS: [[_hit("docs", DOCS_TEXT, 0.9, 1)]],
                REQ_STAY: [[], [_hit("stay", STAY_TEXT, 0.9, 1)]],
            }
        )
        run = conduct_research(_plan(), retriever, max_rounds=2)
        self.assertTrue(run.sufficiency.sufficient)
        self.assertEqual(run.sufficiency.missing_evidence_requirements, ())
        self.assertIn("stay", run.sufficiency.supporting_evidence_ids)

    def test_still_insufficient_after_maximum_rounds(self) -> None:
        retriever = ScriptedRetriever(
            {
                REQ_DOCS: [[_hit("docs", DOCS_TEXT, 0.9, 1)]],
                REQ_STAY: [[], []],
            }
        )
        run = conduct_research(_plan(), retriever, max_rounds=2)
        self.assertFalse(run.sufficiency.sufficient)
        self.assertEqual(run.rounds, 2)
        self.assertEqual(run.max_rounds, 2)
        self.assertEqual(run.sufficiency.missing_evidence_requirements, (REQ_STAY,))

    def test_previously_collected_evidence_is_preserved(self) -> None:
        retriever = ScriptedRetriever(
            {
                REQ_DOCS: [[_hit("docs", DOCS_TEXT, 0.9, 1)]],
                REQ_STAY: [[], [_hit("stay", STAY_TEXT, 0.9, 1)]],
            }
        )
        run = conduct_research(_plan(), retriever, max_rounds=2)
        ids = [item.chunk_id for item in run.collection.items]
        self.assertIn("docs", ids)
        self.assertIn("stay", ids)
        docs_item = next(item for item in run.collection.items if item.chunk_id == "docs")
        self.assertEqual(docs_item.text, DOCS_TEXT)
        self.assertEqual(docs_item.evidence_requirement, REQ_DOCS)

    def test_no_infinite_loop(self) -> None:
        retriever = ScriptedRetriever(
            {
                REQ_DOCS: [[]],
                REQ_STAY: [[]],
            }
        )
        run = conduct_research(_plan(), retriever, max_rounds=DEFAULT_MAX_ROUNDS)
        self.assertEqual(run.rounds, DEFAULT_MAX_ROUNDS)
        self.assertLessEqual(len(retriever.calls), DEFAULT_MAX_ROUNDS * 2)
        self.assertFalse(run.sufficiency.sufficient)


class ResearchLoopIntegrationTests(unittest.TestCase):
    def test_complete_loop_plan_through_additional_research(self) -> None:
        plan = _plan()
        self.assertEqual(len(create_retrieval_plan(plan).instructions), 2)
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
            ]
        )
        inner = Retriever(
            store,
            MiniLMEmbeddingProvider(
                backend=_MapBackend({REQ_DOCS: list(NEAR), REQ_STAY: list(MID)})
            ),
        )
        wrapper = _FirstStayMissRetriever(inner, stay_query=REQ_STAY)
        run = conduct_research(plan, wrapper, max_rounds=2)
        self.assertEqual(run.additional_research_rounds, 1)
        self.assertTrue(run.sufficiency.sufficient)
        self.assertEqual(set(run.sufficiency.satisfied_requirements), {REQ_DOCS, REQ_STAY})
        self.assertIn("docs", [item.chunk_id for item in run.collection.items])
        self.assertIn("stay", run.sufficiency.supporting_evidence_ids)


class _MapBackend:
    def __init__(self, mapping: dict[str, list[float]], dimension: int = DIM) -> None:
        self.mapping = mapping
        self.dimension = dimension

    def encode(self, texts: list[str]) -> list[list[float]]:
        return [list(self.mapping[text]) for text in texts]


class _FirstStayMissRetriever:
    def __init__(self, inner: Retriever, *, stay_query: str) -> None:
        self.inner = inner
        self.stay_query = stay_query
        self.stay_calls = 0

    def retrieve(self, query: str, k: int = 5) -> list[RetrievedEvidence]:
        if query == self.stay_query:
            self.stay_calls += 1
            if self.stay_calls == 1:
                return []
        return self.inner.retrieve(query, k=k)


if __name__ == "__main__":
    unittest.main()
