"""Citation validation tests. No Groq, retrieval, or 27-way experiment."""

from __future__ import annotations

import unittest
from datetime import datetime, timezone

from uae_government_research_agent.chunking.chunk import Chunk
from uae_government_research_agent.citations import (
    CitationValidationError,
    validate_citations,
)
from uae_government_research_agent.evidence.item import Evidence, EvidenceCollection
from uae_government_research_agent.synthesis.result import GroundedStatement, SynthesizedAnswer

ACCESS = datetime(2026, 9, 2, 12, 0, tzinfo=timezone.utc)
URL = (
    "https://u.ae/en/information-and-services/visa-and-emirates-id/"
    "Types-of-visas/Visit-visa"
)
REQ_DOCS = "documents required for a UAE visit visa"
DOCS_ID = "Visit-visa::section::0001"
DOCS_TEXT = "Official sources list documents required for a UAE visit visa including a passport copy."
SUPPORTED = "Official sources list a passport copy among visit visa documents."
UNSUPPORTED = "The visit visa application fee is 999 AED."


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


def _collection(*items: Evidence) -> EvidenceCollection:
    return EvidenceCollection(objective="Establish official facts.", items=items)


def _answer(
    text: str,
    evidence_ids: tuple[str, ...],
    *,
    urls: tuple[str, ...] | None = None,
) -> SynthesizedAnswer:
    return SynthesizedAnswer(
        answer=text,
        statements=(GroundedStatement(text=text, evidence_ids=evidence_ids),),
        cited_evidence_ids=evidence_ids,
        cited_source_urls=urls if urls is not None else ((URL,) if evidence_ids else ()),
    )


class CitationValidationTests(unittest.TestCase):
    def test_accepts_statement_supported_by_cited_evidence(self) -> None:
        collection = _collection(_evidence(DOCS_ID, DOCS_TEXT, REQ_DOCS))
        result = validate_citations(_answer(SUPPORTED, (DOCS_ID,)), collection)
        self.assertTrue(result.valid)
        self.assertEqual(result.issues, ())
        self.assertEqual(result.unknown_evidence_ids, ())

    def test_rejects_unknown_evidence_id(self) -> None:
        collection = _collection(_evidence(DOCS_ID, DOCS_TEXT, REQ_DOCS))
        result = validate_citations(_answer(SUPPORTED, ("missing-id",), urls=()), collection)
        self.assertFalse(result.valid)
        self.assertEqual(result.unknown_evidence_ids, ("missing-id",))
        self.assertIn("not collected", result.reason)

    def test_rejects_statement_not_supported_by_cited_text(self) -> None:
        collection = _collection(_evidence(DOCS_ID, DOCS_TEXT, REQ_DOCS))
        result = validate_citations(_answer(UNSUPPORTED, (DOCS_ID,)), collection)
        self.assertFalse(result.valid)
        self.assertEqual(result.unknown_evidence_ids, ())
        self.assertIn("not supported", result.reason.lower())

    def test_rejects_statement_with_no_evidence_ids(self) -> None:
        collection = _collection(_evidence(DOCS_ID, DOCS_TEXT, REQ_DOCS))
        result = validate_citations(_answer(SUPPORTED, (), urls=()), collection)
        self.assertFalse(result.valid)
        self.assertEqual(result.issues[0].reason, "Statement cites no evidence_ids.")

    def test_rejects_source_url_mismatch(self) -> None:
        collection = _collection(_evidence(DOCS_ID, DOCS_TEXT, REQ_DOCS))
        result = validate_citations(
            _answer(SUPPORTED, (DOCS_ID,), urls=("https://example.com/not-official",)),
            collection,
        )
        self.assertFalse(result.valid)
        self.assertIn("cited_source_urls", result.issues[-1].reason)

    def test_empty_statements_raise(self) -> None:
        collection = _collection(_evidence(DOCS_ID, DOCS_TEXT, REQ_DOCS))
        empty = SynthesizedAnswer(
            answer="unused",
            statements=(),
            cited_evidence_ids=(),
            cited_source_urls=(),
        )
        with self.assertRaises(CitationValidationError):
            validate_citations(empty, collection)

    def test_does_not_retrieve(self) -> None:
        self.assertEqual(
            validate_citations.__code__.co_varnames[:2],
            ("answer", "collection"),
        )
        self.assertNotIn("retriever", validate_citations.__code__.co_varnames)


if __name__ == "__main__":
    unittest.main()
