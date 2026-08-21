"""Load the fixed official-source retrieval evaluation set."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from uae_government_research_agent.evaluation.errors import EvaluationError

DEFAULT_DATASET_PATH = (
    Path(__file__).resolve().parents[3] / "evaluation" / "questions.json"
)


@dataclass(frozen=True)
class EvidenceLocator:
    kind: str
    section: str
    quote: str


@dataclass(frozen=True)
class EvaluationQuestion:
    question_id: str
    question: str
    category: str
    source_url: str
    source_title: str
    source_publisher: str | None
    relevant_section: str
    relevant_evidence: str
    evidence_locator: EvidenceLocator


@dataclass(frozen=True)
class EvaluationDataset:
    dataset_id: str
    version: str
    questions: tuple[EvaluationQuestion, ...]


def load_evaluation_dataset(path: Path | None = None) -> EvaluationDataset:
    """Load ``questions.json``. Path defaults to the repo evaluation set."""
    target = path or DEFAULT_DATASET_PATH
    try:
        payload = json.loads(target.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise EvaluationError(f"Evaluation dataset not found: {target}") from exc
    except OSError as exc:
        raise EvaluationError(f"Could not read evaluation dataset: {target}") from exc
    except json.JSONDecodeError as exc:
        raise EvaluationError(f"Evaluation dataset is not valid JSON: {target}") from exc
    if not isinstance(payload, dict):
        raise EvaluationError("Evaluation dataset must be a JSON object.")
    raw_questions = payload.get("questions")
    if not isinstance(raw_questions, list) or not raw_questions:
        raise EvaluationError("Evaluation dataset must contain a non-empty questions list.")
    questions = tuple(_parse_question(item, index) for index, item in enumerate(raw_questions))
    dataset_id = str(payload.get("dataset_id") or "").strip()
    version = str(payload.get("version") or "").strip()
    if not dataset_id or not version:
        raise EvaluationError("Evaluation dataset must include dataset_id and version.")
    return EvaluationDataset(
        dataset_id=dataset_id,
        version=version,
        questions=questions,
    )


def _parse_question(item: object, index: int) -> EvaluationQuestion:
    if not isinstance(item, dict):
        raise EvaluationError(f"Question at index {index} must be an object.")
    locator = item.get("evidence_locator")
    if not isinstance(locator, dict):
        raise EvaluationError(
            f"Question {item.get('question_id', index)!r} is missing evidence_locator."
        )
    quote = str(locator.get("quote") or "").strip()
    section = str(locator.get("section") or "").strip()
    if not quote or not section:
        raise EvaluationError(
            f"Question {item.get('question_id', index)!r} needs locator section and quote."
        )
    question_id = _required(item, "question_id", index)
    question = _required(item, "question", index)
    return EvaluationQuestion(
        question_id=question_id,
        question=question,
        category=str(item.get("category") or "").strip(),
        source_url=_required(item, "source_url", index),
        source_title=str(item.get("source_title") or "").strip(),
        source_publisher=str(item.get("source_publisher") or "").strip() or None,
        relevant_section=str(item.get("relevant_section") or section),
        relevant_evidence=str(item.get("relevant_evidence") or quote),
        evidence_locator=EvidenceLocator(
            kind=str(locator.get("kind") or "section_quote").strip(),
            section=section,
            quote=quote,
        ),
    )


def _required(item: dict[str, object], field: str, index: int) -> str:
    value = str(item.get(field) or "").strip()
    if not value:
        raise EvaluationError(f"Question at index {index} is missing {field}.")
    return value
