"""Deterministic identifiers for chunks and source documents."""

from __future__ import annotations

from urllib.parse import urlparse

from uae_government_research_agent.ingestion.document import CleanDocument


def source_document_id(document: CleanDocument) -> str:
    path = urlparse(document.metadata.url).path.strip("/")
    if path:
        return path.replace("/", "-")
    host = urlparse(document.metadata.url).netloc
    return host or "document"


def make_chunk_id(document: CleanDocument, strategy: str, index: int) -> str:
    return f"{source_document_id(document)}::{strategy}::{index:04d}"
