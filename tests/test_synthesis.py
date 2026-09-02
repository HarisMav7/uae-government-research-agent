"""Synthesis tests. Groq is mocked; no live API, retrieval, or 27-way experiment."""

from __future__ import annotations

import json
import unittest
from datetime import datetime, timezone

from uae_government_research_agent.chunking.chunk import Chunk
from uae_government_research_agent.evidence.item import Evidence, EvidenceCollection
from uae_government_research_agent.planner.errors import PlanningError
from uae_government_research_agent.planner.plan import ResearchPlan
from uae_government_research_agent.synthesis import (
    SynthesizedAnswer,
    SynthesisError,
    synthesize_answer,
)
from uae_government_research_agent.synthesis.prompts import SYSTEM_PROMPT

ACCESS = datetime(2026, 9, 2, 12, 0, tzinfo=timezone.utc)
URL = (
    "https://u.ae/en/information-and-services/visa-and-emirates-id/"
    "Types-of-visas/Visit-visa"
)
REQ_DOCS = "documents required for a UAE visit visa"
DOCS_ID = "Visit-visa::section::0001"
DOCS_TEXT = "Official sources list documents required for a UAE visit visa including a passport copy."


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


def _evidence(chunk_id: str, text: str, requirement: str) -> Evidence:
    chunk = _chunk(chunk_id, text)
    return Evidence(
        document_id=chunk.source_document_id,
        chunk_id=chunk.chunk_id,
        source_url=chunk.url,
        title=chunk.title,
        text=chunk.text,
        score=0.9,
        rank=1,
        evidence_requirement=requirement,
        chunk=chunk,
    )


def _plan() -> ResearchPlan:
    return ResearchPlan(
        objective="Establish official UAE visit visa document requirements.",
        evidence_requirements=[REQ_DOCS],
        retrieval_strategy="vector",
    )


def _collection(*items: Evidence) -> EvidenceCollection:
    return EvidenceCollection(
        objective="Establish official UAE visit visa document requirements.",
        items=items,
    )


def _valid_output() -> dict[str, object]:
    return {
        "answer": (
            "Official sources list documents required for a UAE visit visa "
            "including a passport copy."
        ),
        "statements": [
            {
                "text": "Official sources list a passport copy among visit visa documents.",
                "evidence_ids": [DOCS_ID],
            }
        ],
    }


class GroundedSynthesisTests(unittest.TestCase):
    def test_synthesizes_from_supplied_evidence_only(self) -> None:
        llm = FakeComplete(_valid_output())
        collection = _collection(_evidence(DOCS_ID, DOCS_TEXT, REQ_DOCS))
        result = synthesize_answer(_plan(), collection, complete=llm)
        self.assertIsInstance(result, SynthesizedAnswer)
        self.assertIn("passport copy", result.answer)
        self.assertEqual(result.cited_evidence_ids, (DOCS_ID,))
        self.assertEqual(result.cited_source_urls, (URL,))
        self.assertEqual(result.statements[0].evidence_ids, (DOCS_ID,))
        self.assertEqual(len(llm.calls), 1)
        self.assertEqual(llm.calls[0]["system"], SYSTEM_PROMPT)
        user = json.loads(llm.calls[0]["user"])
        self.assertEqual(user["evidence"][0]["evidence_id"], DOCS_ID)
        self.assertEqual(user["evidence"][0]["text"], DOCS_TEXT)
        self.assertEqual(user["evidence"][0]["source_url"], URL)
        self.assertIn("Do not invent government facts", llm.calls[0]["system"])
        self.assertIn("Do not retrieve", llm.calls[0]["system"])

    def test_empty_evidence_fails_without_llm(self) -> None:
        llm = FakeComplete(_valid_output())
        with self.assertRaises(SynthesisError) as raised:
            synthesize_answer(_plan(), _collection(), complete=llm)
        self.assertIn("No evidence was collected", str(raised.exception))
        self.assertEqual(llm.calls, [])

    def test_unknown_evidence_id_is_rejected(self) -> None:
        llm = FakeComplete(
            {
                "answer": "Invented fee of 999 AED.",
                "statements": [
                    {"text": "The fee is 999 AED.", "evidence_ids": ["not-in-collection"]}
                ],
            }
        )
        collection = _collection(_evidence(DOCS_ID, DOCS_TEXT, REQ_DOCS))
        with self.assertRaises(SynthesisError) as raised:
            synthesize_answer(_plan(), collection, complete=llm)
        self.assertIn("unknown evidence_id", str(raised.exception).lower())

    def test_invalid_json_is_rejected(self) -> None:
        llm = FakeComplete("The documents required are a passport.")
        collection = _collection(_evidence(DOCS_ID, DOCS_TEXT, REQ_DOCS))
        with self.assertRaises(SynthesisError):
            synthesize_answer(_plan(), collection, complete=llm)

    def test_missing_statements_are_rejected(self) -> None:
        llm = FakeComplete({"answer": "A passport copy is required."})
        collection = _collection(_evidence(DOCS_ID, DOCS_TEXT, REQ_DOCS))
        with self.assertRaises(SynthesisError):
            synthesize_answer(_plan(), collection, complete=llm)

    def test_failed_llm_call_is_rejected(self) -> None:
        llm = FakeComplete(PlanningError("Groq request failed; cannot create a research plan."))
        collection = _collection(_evidence(DOCS_ID, DOCS_TEXT, REQ_DOCS))
        with self.assertRaises(SynthesisError) as raised:
            synthesize_answer(_plan(), collection, complete=llm)
        self.assertIn("LLM call failed", str(raised.exception))

    def test_does_not_accept_a_retriever(self) -> None:
        self.assertEqual(
            synthesize_answer.__code__.co_varnames[:2],
            ("research_plan", "collection"),
        )
        self.assertNotIn("retriever", synthesize_answer.__code__.co_varnames)


if __name__ == "__main__":
    unittest.main()
