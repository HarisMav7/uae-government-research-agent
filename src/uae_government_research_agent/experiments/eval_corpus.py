"""Build and validate the offline evaluation corpus from official source URLs."""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import httpx

from uae_government_research_agent.chunking.ids import source_document_id
from uae_government_research_agent.evaluation.dataset import EvaluationDataset, EvaluationQuestion
from uae_government_research_agent.evaluation.matching import canonicalize_url, chunk_contains_quote
from uae_government_research_agent.experiments.corpus import (
    DEFAULT_CORPUS_PATH,
    CorpusDocument,
)
from uae_government_research_agent.experiments.errors import ExperimentError
from uae_government_research_agent.ingestion.document import CleanDocument, DocumentMetadata
from uae_government_research_agent.ingestion.fetcher import fetch_url
from uae_government_research_agent.ingestion.parse import parse_html
from uae_government_research_agent.ingestion.raw_store import preserve_raw

DEFAULT_RAW_DIR = Path(__file__).resolve().parents[3] / "data" / "raw" / "eval"
REPO_ROOT = Path(__file__).resolve().parents[3]


@dataclass(frozen=True)
class EvaluationSource:
    url: str
    title: str
    publisher: str


def unique_evaluation_sources(dataset: EvaluationDataset) -> tuple[EvaluationSource, ...]:
    """Deduplicate evaluation URLs in first-seen question order."""
    sources: list[EvaluationSource] = []
    seen: set[str] = set()
    for question in dataset.questions:
        key = canonicalize_url(question.source_url)
        if key in seen:
            continue
        seen.add(key)
        publisher = question.source_publisher or "Unknown official source"
        sources.append(
            EvaluationSource(
                url=question.source_url,
                title=question.source_title,
                publisher=publisher,
            )
        )
    if not sources:
        raise ExperimentError("Evaluation dataset has no source URLs.")
    return tuple(sources)


def validate_eval_corpus(
    corpus: Sequence[CorpusDocument],
    dataset: EvaluationDataset,
) -> None:
    """Require every question URL and evidence quote to exist in the corpus."""
    by_url = {
        canonicalize_url(item.document.metadata.url): item for item in corpus
    }
    missing_urls: list[str] = []
    missing_quotes: list[str] = []
    for question in dataset.questions:
        item = by_url.get(canonicalize_url(question.source_url))
        if item is None:
            missing_urls.append(question.question_id)
            continue
        if not _quote_in_document(item, question):
            missing_quotes.append(question.question_id)
    if missing_urls or missing_quotes:
        parts = []
        if missing_urls:
            parts.append("missing source_url for " + ", ".join(missing_urls))
        if missing_quotes:
            parts.append("missing evidence quote for " + ", ".join(missing_quotes))
        raise ExperimentError("Eval corpus validation failed: " + "; ".join(parts) + ".")


def build_eval_corpus(
    dataset: EvaluationDataset,
    *,
    raw_dir: Path,
    client: httpx.Client | None = None,
    access_time: datetime | None = None,
    output_path: Path | None = DEFAULT_CORPUS_PATH,
) -> tuple[CorpusDocument, ...]:
    """Fetch official evaluation URLs with the existing ingestion pipeline."""
    retrieved_at = access_time or datetime.now(timezone.utc)
    if retrieved_at.tzinfo is None:
        retrieved_at = retrieved_at.replace(tzinfo=timezone.utc)
    documents: list[CorpusDocument] = []
    for source in unique_evaluation_sources(dataset):
        raw = fetch_url(source.url, client=client)
        raw_path = preserve_raw(raw, raw_dir, access_time=retrieved_at)
        parsed = parse_html(raw.text, base_url=raw.url)
        title = parsed.title or source.title
        document = CleanDocument(
            text=parsed.text,
            metadata=DocumentMetadata(
                source=source.publisher,
                title=title,
                url=source.url,
                access_time=retrieved_at,
            ),
            raw_path=raw_path,
        )
        documents.append(
            CorpusDocument(
                document=document,
                html=raw.text,
                document_id=source_document_id(document),
            )
        )
    corpus = tuple(documents)
    validate_eval_corpus(corpus, dataset)
    if output_path is not None:
        write_eval_corpus(corpus, output_path, dataset=dataset)
    return corpus


def write_eval_corpus(
    corpus: Sequence[CorpusDocument],
    path: Path,
    *,
    dataset: EvaluationDataset | None = None,
) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "corpus_id": "uae-visit-visa-eval-corpus-v1",
        "dataset_id": dataset.dataset_id if dataset is not None else "",
        "dataset_version": dataset.version if dataset is not None else "",
        "document_count": len(corpus),
        "documents": [_document_to_json(item) for item in corpus],
    }
    path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return path


def _quote_in_document(item: CorpusDocument, question: EvaluationQuestion) -> bool:
    quote = question.evidence_locator.quote
    if chunk_contains_quote(item.document.text, quote):
        return True
    if item.html and chunk_contains_quote(item.html, quote):
        return True
    return False


def _document_to_json(item: CorpusDocument) -> dict[str, object]:
    document = item.document
    raw_path = document.raw_path
    stored_raw = None
    if raw_path is not None:
        try:
            stored_raw = raw_path.resolve().relative_to(REPO_ROOT).as_posix()
        except ValueError:
            stored_raw = raw_path.as_posix()
    return {
        "document_id": item.document_id or source_document_id(document),
        "source": document.metadata.source,
        "title": document.metadata.title,
        "url": document.metadata.url,
        "access_time": document.metadata.access_time.isoformat(),
        "text": document.text,
        "html": item.html,
        "raw_path": stored_raw,
    }
