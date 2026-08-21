"""Local source corpus for the chunking × embedding experiment. No HTTP."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from uae_government_research_agent.experiments.errors import ExperimentError
from uae_government_research_agent.ingestion.document import CleanDocument, DocumentMetadata

DEFAULT_CORPUS_PATH = (
    Path(__file__).resolve().parents[3] / "data" / "processed" / "eval_corpus.json"
)


@dataclass(frozen=True)
class CorpusDocument:
    document: CleanDocument
    html: str | None = None
    document_id: str | None = None


def load_corpus(path: Path | None = None) -> tuple[CorpusDocument, ...]:
    """Load a JSON corpus of already-ingested official pages."""
    target = path or DEFAULT_CORPUS_PATH
    try:
        payload = json.loads(target.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ExperimentError(
            f"Experiment corpus not found: {target}. "
            "Provide local ingested documents; the runner does not fetch pages."
        ) from exc
    except OSError as exc:
        raise ExperimentError(f"Could not read experiment corpus: {target}") from exc
    except json.JSONDecodeError as exc:
        raise ExperimentError(f"Experiment corpus is not valid JSON: {target}") from exc
    if not isinstance(payload, dict):
        raise ExperimentError("Experiment corpus must be a JSON object.")
    raw_documents = payload.get("documents")
    if not isinstance(raw_documents, list) or not raw_documents:
        raise ExperimentError("Experiment corpus must contain a non-empty documents list.")
    return tuple(_parse_document(item, index) for index, item in enumerate(raw_documents))


def _parse_document(item: object, index: int) -> CorpusDocument:
    if not isinstance(item, dict):
        raise ExperimentError(f"Corpus document at index {index} must be an object.")
    text = str(item.get("text") or "").strip()
    url = str(item.get("url") or "").strip()
    title = str(item.get("title") or "").strip()
    source = str(item.get("source") or "").strip()
    access_raw = str(item.get("access_time") or "").strip()
    if not text or not url or not title or not source or not access_raw:
        raise ExperimentError(
            f"Corpus document at index {index} needs source, title, url, access_time, and text."
        )
    try:
        access_time = datetime.fromisoformat(access_raw)
    except ValueError as exc:
        raise ExperimentError(
            f"Corpus document at index {index} has an invalid access_time."
        ) from exc
    html = item.get("html")
    html_text = str(html) if isinstance(html, str) and html.strip() else None
    raw_path_value = item.get("raw_path")
    raw_path = Path(str(raw_path_value)) if raw_path_value else None
    document_id = str(item.get("document_id") or "").strip() or None
    document = CleanDocument(
        text=text,
        metadata=DocumentMetadata(
            source=source,
            title=title,
            url=url,
            access_time=access_time,
        ),
        raw_path=raw_path,
    )
    return CorpusDocument(
        document=document,
        html=html_text,
        document_id=document_id,
    )
