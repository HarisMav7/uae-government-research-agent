"""Score top-K retrieval against the fixed official evaluation set."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from uae_government_research_agent.evaluation.dataset import (
    EvaluationDataset,
    EvaluationQuestion,
)
from uae_government_research_agent.evaluation.errors import EvaluationError
from uae_government_research_agent.evaluation.matching import is_relevant_chunk
from uae_government_research_agent.retrieval.evidence import RetrievedEvidence


class SupportsRetrieve(Protocol):
    def retrieve(self, query: str, k: int = 5) -> list[RetrievedEvidence]: ...


@dataclass(frozen=True)
class QuestionResult:
    question_id: str
    k: int
    hit_at_k: bool
    recall_at_k: float
    precision_at_k: float
    reciprocal_rank: float
    first_relevant_rank: int | None
    relevant_in_k: int
    retrieved_count: int


@dataclass(frozen=True)
class EvaluationReport:
    dataset_id: str
    k: int
    question_count: int
    hit_at_k: float
    recall_at_k: float
    precision_at_k: float
    mrr: float
    coverage: float
    results: tuple[QuestionResult, ...]


def score_question(
    question: EvaluationQuestion,
    retrieved: list[RetrievedEvidence],
    k: int,
) -> QuestionResult:
    """Score one question from already-retrieved evidence. No model calls."""
    _require_k(k)
    top = retrieved[:k]
    relevant_ranks = [
        item.rank
        for item in top
        if is_relevant_chunk(item.chunk, question)
    ]
    relevant_in_k = len(relevant_ranks)
    hit = relevant_in_k > 0
    first_rank = min(relevant_ranks) if relevant_ranks else None
    reciprocal = (1.0 / first_rank) if first_rank else 0.0
    recall = 1.0 if hit else 0.0
    return QuestionResult(
        question_id=question.question_id,
        k=k,
        hit_at_k=hit,
        recall_at_k=recall,
        precision_at_k=relevant_in_k / k,
        reciprocal_rank=reciprocal,
        first_relevant_rank=first_rank,
        relevant_in_k=relevant_in_k,
        retrieved_count=len(top),
    )


def aggregate_results(
    dataset: EvaluationDataset,
    results: list[QuestionResult],
    k: int,
) -> EvaluationReport:
    _require_k(k)
    if not results:
        raise EvaluationError("Cannot aggregate an empty result list.")
    n = len(results)
    hit_rate = sum(1.0 if item.hit_at_k else 0.0 for item in results) / n
    precision = sum(item.precision_at_k for item in results) / n
    mrr = sum(item.reciprocal_rank for item in results) / n
    recall = sum(item.recall_at_k for item in results) / n
    return EvaluationReport(
        dataset_id=dataset.dataset_id,
        k=k,
        question_count=n,
        hit_at_k=hit_rate,
        recall_at_k=recall,
        precision_at_k=precision,
        mrr=mrr,
        coverage=hit_rate,
        results=tuple(results),
    )


def evaluate_retriever(
    retriever: SupportsRetrieve,
    dataset: EvaluationDataset,
    k: int = 5,
) -> EvaluationReport:
    """Run the same questions through a retriever and score quote-in-context hits."""
    _require_k(k)
    if not dataset.questions:
        raise EvaluationError("Evaluation dataset has no questions.")
    results = [
        score_question(question, retriever.retrieve(question.question, k=k), k)
        for question in dataset.questions
    ]
    return aggregate_results(dataset, results, k)


def _require_k(k: int) -> None:
    if k < 1:
        raise EvaluationError("k must be >= 1.")
