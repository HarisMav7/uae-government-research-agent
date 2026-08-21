"""Deterministic relevance: official URL + verbatim evidence quote in chunk text."""

from __future__ import annotations

from urllib.parse import urlparse

from uae_government_research_agent.chunking.chunk import Chunk
from uae_government_research_agent.evaluation.dataset import EvaluationQuestion


def normalize_text(text: str) -> str:
    """Case-fold and collapse whitespace so quote matching is stable across chunks."""
    return " ".join(text.replace("\u00a0", " ").split()).casefold()


def canonicalize_url(url: str) -> str:
    """Compare official locators without www or trailing-slash differences."""
    parsed = urlparse(url.strip())
    host = parsed.netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    path = parsed.path.rstrip("/")
    scheme = (parsed.scheme or "https").lower()
    return f"{scheme}://{host}{path}"


def chunk_contains_quote(text: str, quote: str) -> bool:
    if not quote.strip():
        return False
    return normalize_text(quote) in normalize_text(text)


def is_relevant_chunk(chunk: Chunk, question: EvaluationQuestion) -> bool:
    """A hit is the locator quote on the same official source URL as the question."""
    if canonicalize_url(chunk.url) != canonicalize_url(question.source_url):
        return False
    return chunk_contains_quote(chunk.text, question.evidence_locator.quote)
