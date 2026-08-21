"""Deterministic retrieval evaluation against the fixed official dataset."""

from uae_government_research_agent.evaluation.dataset import (
    DEFAULT_DATASET_PATH,
    EvaluationDataset,
    EvaluationQuestion,
    EvidenceLocator,
    load_evaluation_dataset,
)
from uae_government_research_agent.evaluation.errors import EvaluationError
from uae_government_research_agent.evaluation.evaluator import (
    EvaluationReport,
    QuestionResult,
    aggregate_results,
    evaluate_retriever,
    score_question,
)
from uae_government_research_agent.evaluation.matching import (
    canonicalize_url,
    chunk_contains_quote,
    is_relevant_chunk,
    normalize_text,
)

__all__ = [
    "DEFAULT_DATASET_PATH",
    "EvaluationDataset",
    "EvaluationError",
    "EvaluationQuestion",
    "EvaluationReport",
    "EvidenceLocator",
    "QuestionResult",
    "aggregate_results",
    "canonicalize_url",
    "chunk_contains_quote",
    "evaluate_retriever",
    "is_relevant_chunk",
    "load_evaluation_dataset",
    "normalize_text",
    "score_question",
]
