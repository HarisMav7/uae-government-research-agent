"""End-to-end orchestration tests. Groq is mocked; no 27-way experiment."""

from __future__ import annotations

import json
import unittest
from datetime import datetime, timezone

from uae_government_research_agent.chunking.chunk import Chunk
from uae_government_research_agent.planner.plan import ResearchPlan
from uae_government_research_agent.research import conduct_research, run_research
from uae_government_research_agent.retrieval.evidence import RetrievedEvidence

ACCESS = datetime(2026, 9, 2, 12, 0, tzinfo=timezone.utc)
URL = (
    "https://u.ae/en/information-and-services/visa-and-emirates-id/"
    "Types-of-visas/Visit-visa"
)
REQ_DOCS = "qualification certificate attested for jobseeker visit visa"
REQ_STAY = "permitted stay duration of ninety days"
DOCS_TEXT = "A jobseeker visit visa requires a qualification certificate attested."
STAY_TEXT = "The permitted stay duration of ninety days may be extended."
QUESTION = "What documents and stay duration apply to a jobseeker visit visa?"


class FakeComplete:
    def __init__(self, output: str | object | BaseException) -> None:
        self.output = output
        self.calls: list[dict[str, str]] = []

    def __call__(self, *, system: str, user: str) -> str:
        self.calls.append({"system": system, "user": user})
        if isinstance(self.output, BaseException):
            raise self.output
        if isinstance(self.output, str):
            return self.output
        return json.dumps(self.output)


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


def _sufficient_retriever() -> ScriptedRetriever:
    return ScriptedRetriever(
        {
            REQ_DOCS: [[_hit("docs", DOCS_TEXT, 0.9, 1)]],
            REQ_STAY: [[_hit("stay", STAY_TEXT, 0.9, 1)]],
        }
    )


def _missing_stay_retriever() -> ScriptedRetriever:
    return ScriptedRetriever(
        {
            REQ_DOCS: [[_hit("docs", DOCS_TEXT, 0.9, 1)]],
            REQ_STAY: [[], []],
        }
    )


def _supported_synthesis() -> dict[str, object]:
    return {
        "answer": (
            "A jobseeker visit visa requires a qualification certificate attested. "
            "The permitted stay duration of ninety days may be extended."
        ),
        "statements": [
            {
                "text": "A jobseeker visit visa requires a qualification certificate attested.",
                "evidence_ids": ["docs"],
            },
            {
                "text": "The permitted stay duration of ninety days may be extended.",
                "evidence_ids": ["stay"],
            },
        ],
    }


def _unsupported_synthesis() -> dict[str, object]:
    return {
        "answer": "The visit visa application fee is 999 AED.",
        "statements": [
            {
                "text": "The visit visa application fee is 999 AED.",
                "evidence_ids": ["docs"],
            }
        ],
    }


def _planner_output() -> dict[str, object]:
    return {
        "objective": "Establish jobseeker documents and stay duration.",
        "evidence_requirements": [REQ_DOCS, REQ_STAY],
        "retrieval_strategy": "Retrieve official UAE government visit visa material.",
    }


class OrchestrationTests(unittest.TestCase):
    def test_publishes_answer_when_sufficient_and_citations_valid(self) -> None:
        llm = FakeComplete(_supported_synthesis())
        outcome = run_research(
            _sufficient_retriever(),
            research_plan=_plan(),
            synthesize_complete=llm,
        )
        self.assertTrue(outcome.run.sufficiency.sufficient)
        self.assertTrue(outcome.published)
        self.assertIsNotNone(outcome.answer)
        self.assertIn("qualification certificate", outcome.answer)
        self.assertEqual(outcome.cited_evidence_ids, ("docs", "stay"))
        self.assertEqual(outcome.cited_source_urls, (URL,))
        self.assertTrue(outcome.citations.valid)
        self.assertEqual(len(llm.calls), 1)

    def test_insufficient_evidence_skips_synthesis(self) -> None:
        llm = FakeComplete(_supported_synthesis())
        outcome = run_research(
            _missing_stay_retriever(),
            research_plan=_plan(),
            synthesize_complete=llm,
        )
        self.assertFalse(outcome.run.sufficiency.sufficient)
        self.assertFalse(outcome.published)
        self.assertIsNone(outcome.synthesized)
        self.assertIsNone(outcome.citations)
        self.assertIsNone(outcome.answer)
        self.assertEqual(llm.calls, [])
        self.assertIn("missing", outcome.reason.lower())

    def test_invalid_citations_are_not_published(self) -> None:
        llm = FakeComplete(_unsupported_synthesis())
        outcome = run_research(
            _sufficient_retriever(),
            research_plan=_plan(),
            synthesize_complete=llm,
        )
        self.assertTrue(outcome.run.sufficiency.sufficient)
        self.assertFalse(outcome.published)
        self.assertIsNone(outcome.answer)
        self.assertIsNotNone(outcome.synthesized)
        self.assertFalse(outcome.citations.valid)

    def test_question_runs_planner_then_pipeline(self) -> None:
        planner = FakeComplete(_planner_output())
        synthesizer = FakeComplete(_supported_synthesis())
        outcome = run_research(
            _sufficient_retriever(),
            research_question=QUESTION,
            plan_complete=planner,
            synthesize_complete=synthesizer,
        )
        self.assertEqual(outcome.question, QUESTION)
        self.assertEqual(len(planner.calls), 1)
        self.assertEqual(planner.calls[0]["user"], QUESTION)
        self.assertTrue(outcome.published)
        self.assertEqual(len(synthesizer.calls), 1)

    def test_does_not_bypass_conduct_research(self) -> None:
        retriever = _sufficient_retriever()
        run = conduct_research(_plan(), retriever, max_rounds=2)
        outcome = run_research(
            _sufficient_retriever(),
            research_plan=_plan(),
            synthesize_complete=FakeComplete(_supported_synthesis()),
        )
        self.assertEqual(outcome.run.rounds, run.rounds)
        self.assertEqual(outcome.run.sufficiency.sufficient, run.sufficiency.sufficient)


if __name__ == "__main__":
    unittest.main()
