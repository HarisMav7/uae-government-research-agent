"""Eval corpus builder tests. HTTP is mocked; no live government fetches."""

from __future__ import annotations

import json
import unittest
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx

from uae_government_research_agent.evaluation.dataset import (
    EvaluationDataset,
    EvaluationQuestion,
    EvidenceLocator,
    load_evaluation_dataset,
)
from uae_government_research_agent.experiments.corpus import (
    DEFAULT_CORPUS_PATH,
    CorpusDocument,
    load_corpus,
)
from uae_government_research_agent.experiments.errors import ExperimentError
from uae_government_research_agent.experiments.eval_corpus import (
    build_eval_corpus,
    unique_evaluation_sources,
    validate_eval_corpus,
)
from uae_government_research_agent.ingestion.document import CleanDocument, DocumentMetadata

ACCESS = datetime(2026, 8, 22, 12, 0, tzinfo=timezone.utc)
UAE_URL = (
    "https://u.ae/en/information-and-services/visa-and-emirates-id/"
    "Visa-information/do-you-need-an-entry-permit-or-a-visa-to-enter-the-uae"
)
GDRFA_URL = "https://gdrfad.gov.ae/en/services/f9e586fe-0642-11ec-0320-0050569629e8"
GCC_QUOTE = "GCC citizens do not need a visa to enter the UAE"
OFFICE_QUOTE = "Only accredited tourism offices in the emirate can issue this kind of visa"


def _question(
    question_id: str,
    url: str,
    quote: str,
    *,
    title: str,
    publisher: str,
) -> EvaluationQuestion:
    return EvaluationQuestion(
        question_id=question_id,
        question=f"Question {question_id}",
        category="direct_factual",
        source_url=url,
        source_title=title,
        source_publisher=publisher,
        relevant_section="Section",
        relevant_evidence=quote,
        evidence_locator=EvidenceLocator(kind="section_quote", section="Section", quote=quote),
    )


def _dataset() -> EvaluationDataset:
    uae_title = "Check if you need a visa to enter the UAE"
    gdrfa_title = "Issuance of a single-entry tourist visa"
    uae_pub = "The Official Platform of the UAE Government"
    gdrfa_pub = "General Directorate of Residency and Foreigners Affairs - Dubai"
    return EvaluationDataset(
        dataset_id="uae-visit-visa-eval-v1",
        version="1.0",
        questions=(
            _question("Q01", UAE_URL, GCC_QUOTE, title=uae_title, publisher=uae_pub),
            _question("Q03", UAE_URL, "Passports must be valid for at least 6 months", title=uae_title, publisher=uae_pub),
            _question("Q04", GDRFA_URL, OFFICE_QUOTE, title=gdrfa_title, publisher=gdrfa_pub),
        ),
    )


def _html(title: str, body: str) -> str:
    return (
        "<!DOCTYPE html><html><head><title>"
        f"{title}</title></head><body><main><p>{body}</p></main></body></html>"
    )


def _client() -> httpx.Client:
    pages = {
        UAE_URL: _html(
            "Check if you need a visa to enter the UAE | The Official Platform of the UAE Government",
            f"{GCC_QUOTE}. Passports must be valid for at least 6 months from the date of entry into the UAE.",
        ),
        GDRFA_URL: _html(
            "Issuance of a single-entry tourist visa",
            OFFICE_QUOTE,
        ),
    }

    def handler(request: httpx.Request) -> httpx.Response:
        html = pages.get(str(request.url))
        if html is None:
            return httpx.Response(404, text="missing", request=request)
        return httpx.Response(
            200,
            text=html,
            headers={"content-type": "text/html; charset=utf-8"},
            request=request,
        )

    return httpx.Client(transport=httpx.MockTransport(handler))


def _doc(url: str, text: str) -> CorpusDocument:
    document = CleanDocument(
        text=text,
        metadata=DocumentMetadata(
            source="The Official Platform of the UAE Government",
            title="Page",
            url=url,
            access_time=ACCESS,
        ),
    )
    return CorpusDocument(document=document, html=None, document_id="doc")


class UniqueSourceTests(unittest.TestCase):
    def test_real_dataset_has_eight_unique_official_urls(self) -> None:
        dataset = load_evaluation_dataset()
        sources = unique_evaluation_sources(dataset)
        self.assertEqual(len(sources), 8)
        self.assertEqual(len({item.url for item in sources}), 8)
        for item in sources:
            self.assertTrue(
                "u.ae" in item.url or "gdrfad.gov.ae" in item.url,
                msg=item.url,
            )

    def test_shared_question_urls_are_deduplicated_in_order(self) -> None:
        sources = unique_evaluation_sources(_dataset())
        self.assertEqual([item.url for item in sources], [UAE_URL, GDRFA_URL])


class ValidationTests(unittest.TestCase):
    def test_validation_requires_every_source_url(self) -> None:
        corpus = (_doc(UAE_URL, f"{GCC_QUOTE}. Passports must be valid for at least 6 months"),)
        with self.assertRaises(ExperimentError) as raised:
            validate_eval_corpus(corpus, _dataset())
        self.assertIn("Q04", str(raised.exception))

    def test_validation_requires_every_quote_in_the_matching_document(self) -> None:
        corpus = (
            _doc(UAE_URL, GCC_QUOTE),
            _doc(GDRFA_URL, OFFICE_QUOTE),
        )
        with self.assertRaises(ExperimentError) as raised:
            validate_eval_corpus(corpus, _dataset())
        self.assertIn("Q03", str(raised.exception))

    def test_www_url_matches_canonical_source(self) -> None:
        corpus = (
            _doc(UAE_URL, f"{GCC_QUOTE}. Passports must be valid for at least 6 months"),
            _doc("https://www.gdrfad.gov.ae/en/services/f9e586fe-0642-11ec-0320-0050569629e8", OFFICE_QUOTE),
        )
        validate_eval_corpus(corpus, _dataset())


class BuildCorpusTests(unittest.TestCase):
    def test_build_writes_validated_json_using_ingestion(self) -> None:
        dataset = _dataset()
        client = _client()
        self.addCleanup(client.close)
        with TemporaryDirectory() as tmp:
            raw_dir = Path(tmp) / "raw"
            output = Path(tmp) / "eval_corpus.json"
            corpus = build_eval_corpus(
                dataset,
                raw_dir=raw_dir,
                client=client,
                access_time=ACCESS,
                output_path=output,
            )
            self.assertEqual(len(corpus), 2)
            self.assertTrue(all(item.document.raw_path and item.document.raw_path.exists() for item in corpus))
            loaded = load_corpus(output)
            self.assertEqual(len(loaded), 2)
            payload = json.loads(output.read_text(encoding="utf-8"))
            first = payload["documents"][0]
            self.assertEqual(first["url"], UAE_URL)
            self.assertIn("document_id", first)
            self.assertIn("access_time", first)
            self.assertIn("text", first)
            self.assertIn("html", first)
            self.assertIn(GCC_QUOTE, first["text"])
            validate_eval_corpus(loaded, dataset)


class WrittenCorpusTests(unittest.TestCase):
    def test_offline_eval_corpus_covers_every_question(self) -> None:
        self.assertTrue(DEFAULT_CORPUS_PATH.is_file(), "data/processed/eval_corpus.json is missing")
        dataset = load_evaluation_dataset()
        corpus = load_corpus(DEFAULT_CORPUS_PATH)
        self.assertEqual(len(corpus), 8)
        validate_eval_corpus(corpus, dataset)
        first = corpus[0].document
        self.assertTrue(first.metadata.url)
        self.assertTrue(first.metadata.title)
        self.assertTrue(first.metadata.access_time)
        self.assertTrue(corpus[0].document_id)
        self.assertTrue(corpus[0].html)


if __name__ == "__main__":
    unittest.main()
