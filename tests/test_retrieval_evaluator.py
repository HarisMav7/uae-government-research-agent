"""Retrieval evaluator tests. Fake retrievers only; no model or API calls."""

from __future__ import annotations

import unittest
from datetime import datetime, timezone
from pathlib import Path

from uae_government_research_agent.chunking.chunk import Chunk
from uae_government_research_agent.embeddings.providers import MiniLMEmbeddingProvider
from uae_government_research_agent.embeddings.types import EmbeddedChunk
from uae_government_research_agent.evaluation import (
    EvaluationError,
    EvaluationQuestion,
    EvidenceLocator,
    evaluate_retriever,
    load_evaluation_dataset,
    score_question,
)
from uae_government_research_agent.evaluation.dataset import EvaluationDataset
from uae_government_research_agent.evaluation.matching import (
    canonicalize_url,
    is_relevant_chunk,
    normalize_text,
)
from uae_government_research_agent.retrieval.evidence import RetrievedEvidence
from uae_government_research_agent.retrieval.retriever import Retriever
from uae_government_research_agent.vectorstore import FaissVectorStore

ACCESS = datetime(2026, 8, 21, 12, 0, tzinfo=timezone.utc)
QUOTE = "GCC citizens do not need a visa to enter the UAE"
SOURCE = (
    "https://u.ae/en/information-and-services/visa-and-emirates-id/"
    "Visa-information/do-you-need-an-entry-permit-or-a-visa-to-enter-the-uae"
)
ROOT = Path(__file__).resolve().parents[1]
DATASET_PATH = ROOT / "evaluation" / "questions.json"
DIM = 4
NEAR = (1.0, 0.0, 0.0, 0.0)
FAR = (0.0, 0.0, 1.0, 0.0)


def _question(
    *,
    question_id: str = "Q01",
    question: str = "Do GCC citizens need a visa to enter the UAE?",
    source_url: str = SOURCE,
    quote: str = QUOTE,
) -> EvaluationQuestion:
    return EvaluationQuestion(
        question_id=question_id,
        question=question,
        category="direct_factual",
        source_url=source_url,
        source_title="Check if you need a visa to enter the UAE",
        source_publisher="The Official Platform of the UAE Government",
        relevant_section="Check if you need a visa to enter the UAE",
        relevant_evidence=QUOTE + ". Some of the other nationalities can obtain a visa on arrival.",
        evidence_locator=EvidenceLocator(
            kind="section_quote",
            section="Check if you need a visa to enter the UAE",
            quote=quote,
        ),
    )


def _chunk(
    chunk_id: str,
    text: str,
    *,
    url: str = SOURCE,
    section: str = "Check if you need a visa to enter the UAE",
) -> Chunk:
    return Chunk(
        chunk_id=chunk_id,
        text=text,
        source="The Official Platform of the UAE Government",
        title="Check if you need a visa to enter the UAE",
        url=url,
        section=section,
        access_time=ACCESS,
        source_document_id="do-you-need-an-entry-permit-or-a-visa-to-enter-the-uae",
        strategy="paragraph",
    )


def _evidence(chunk: Chunk, score: float, rank: int) -> RetrievedEvidence:
    return RetrievedEvidence(chunk=chunk, score=score, rank=rank)


class FixedRetriever:
    def __init__(self, mapping: dict[str, list[RetrievedEvidence]]) -> None:
        self.mapping = mapping
        self.calls: list[tuple[str, int]] = []

    def retrieve(self, query: str, k: int = 5) -> list[RetrievedEvidence]:
        self.calls.append((query, k))
        return list(self.mapping.get(query, [])[:k])


class MapBackend:
    def __init__(self, mapping: dict[str, list[float]], dimension: int = DIM) -> None:
        self.mapping = mapping
        self.dimension = dimension

    def encode(self, texts: list[str]) -> list[list[float]]:
        return [list(self.mapping[text]) for text in texts]


class MatchingTests(unittest.TestCase):
    def test_whitespace_and_case_do_not_break_quote_match(self) -> None:
        chunk = _chunk(
            "hit",
            "GCC   CITIZENS do not need a visa\nto enter the UAE. Other rules follow.",
        )
        self.assertTrue(is_relevant_chunk(chunk, _question()))
        self.assertEqual(
            normalize_text("GCC   citizens\ndo not need"),
            "gcc citizens do not need",
        )

    def test_same_quote_on_unofficial_url_is_not_relevant(self) -> None:
        chunk = _chunk(
            "blog",
            QUOTE,
            url="https://example.com/uae-visa-blog",
        )
        self.assertFalse(is_relevant_chunk(chunk, _question()))

    def test_www_and_trailing_slash_are_the_same_official_url(self) -> None:
        self.assertEqual(
            canonicalize_url(SOURCE + "/"),
            canonicalize_url(SOURCE.replace("https://u.ae", "https://www.u.ae")),
        )
        chunk = _chunk("hit", QUOTE, url="https://www.u.ae" + SOURCE.removeprefix("https://u.ae") + "/")
        self.assertTrue(is_relevant_chunk(chunk, _question()))


class ScoreQuestionTests(unittest.TestCase):
    def test_hit_at_rank_one(self) -> None:
        result = score_question(
            _question(),
            [
                _evidence(_chunk("hit", f"Note. {QUOTE}."), 0.9, 1),
                _evidence(_chunk("miss", "Unrelated passport fees."), 0.2, 2),
            ],
            k=2,
        )
        self.assertTrue(result.hit_at_k)
        self.assertEqual(result.recall_at_k, 1.0)
        self.assertEqual(result.precision_at_k, 0.5)
        self.assertEqual(result.reciprocal_rank, 1.0)
        self.assertEqual(result.first_relevant_rank, 1)

    def test_first_relevant_at_rank_two_sets_mrr(self) -> None:
        result = score_question(
            _question(),
            [
                _evidence(_chunk("miss", "Unrelated astronomy."), 0.8, 1),
                _evidence(_chunk("hit", QUOTE), 0.7, 2),
            ],
            k=2,
        )
        self.assertTrue(result.hit_at_k)
        self.assertEqual(result.reciprocal_rank, 0.5)
        self.assertEqual(result.first_relevant_rank, 2)

    def test_miss_when_quote_absent_from_topk(self) -> None:
        result = score_question(
            _question(),
            [_evidence(_chunk("miss", "Tourist visa categories only."), 0.4, 1)],
            k=1,
        )
        self.assertFalse(result.hit_at_k)
        self.assertEqual(result.recall_at_k, 0.0)
        self.assertEqual(result.precision_at_k, 0.0)
        self.assertEqual(result.reciprocal_rank, 0.0)
        self.assertIsNone(result.first_relevant_rank)

    def test_invalid_k_is_rejected(self) -> None:
        with self.assertRaises(EvaluationError):
            score_question(_question(), [], k=0)


class EvaluateRetrieverTests(unittest.TestCase):
    def test_evaluate_retriever_is_deterministic_and_uses_fixed_questions(self) -> None:
        q1 = _question()
        q2 = _question(
            question_id="Q03",
            question="How long must a passport remain valid to enter the UAE?",
            quote="Passports must be valid for at least 6 months from the date of entry into the UAE",
        )
        dataset = EvaluationDataset(
            dataset_id="uae-visit-visa-eval-v1",
            version="1.0",
            questions=(q1, q2),
        )
        retriever = FixedRetriever(
            {
                q1.question: [
                    _evidence(_chunk("gcc", QUOTE), 0.99, 1),
                ],
                q2.question: [
                    _evidence(_chunk("other", "No passport sentence here."), 0.5, 1),
                ],
            }
        )
        first = evaluate_retriever(retriever, dataset, k=1)
        second = evaluate_retriever(retriever, dataset, k=1)
        self.assertEqual(first, second)
        self.assertEqual(first.question_count, 2)
        self.assertEqual(first.hit_at_k, 0.5)
        self.assertEqual(first.recall_at_k, 0.5)
        self.assertEqual(first.coverage, 0.5)
        self.assertEqual(first.mrr, 0.5)
        self.assertEqual(first.precision_at_k, 0.5)
        self.assertEqual([call[0] for call in retriever.calls], [q1.question, q2.question] * 2)

    def test_real_retriever_with_fake_vectors_scores_the_quote_hit(self) -> None:
        question = _question()
        store = FaissVectorStore(DIM)
        store.add(
            [
                EmbeddedChunk(
                    chunk=_chunk("hit", QUOTE),
                    vector=NEAR,
                    model_id="fake-test-model",
                    normalized=True,
                ),
                EmbeddedChunk(
                    chunk=_chunk("far", "Unrelated astronomy."),
                    vector=FAR,
                    model_id="fake-test-model",
                    normalized=True,
                ),
            ]
        )
        provider = MiniLMEmbeddingProvider(
            backend=MapBackend({question.question: list(NEAR)})
        )
        dataset = EvaluationDataset(
            dataset_id="uae-visit-visa-eval-v1",
            version="1.0",
            questions=(question,),
        )
        report = evaluate_retriever(Retriever(store, provider), dataset, k=1)
        self.assertEqual(report.hit_at_k, 1.0)
        self.assertEqual(report.mrr, 1.0)
        self.assertTrue(report.results[0].hit_at_k)


class DatasetLoaderTests(unittest.TestCase):
    def test_loads_the_fixed_official_evaluation_set(self) -> None:
        dataset = load_evaluation_dataset(DATASET_PATH)
        self.assertEqual(dataset.dataset_id, "uae-visit-visa-eval-v1")
        self.assertEqual(len(dataset.questions), 15)
        first = dataset.questions[0]
        self.assertEqual(first.question_id, "Q01")
        self.assertIn("GCC citizens", first.evidence_locator.quote)


if __name__ == "__main__":
    unittest.main()
