"""Ingestion for the first official UAE Visit Visa source."""

from uae_government_research_agent.ingestion.document import (
    CleanDocument,
    DocumentMetadata,
)
from uae_government_research_agent.ingestion.fetcher import FetchError, RawResponse, fetch_url
from uae_government_research_agent.ingestion.parse import parse_html
from uae_government_research_agent.ingestion.pipeline import ingest
from uae_government_research_agent.ingestion.raw_store import preserve_raw
from uae_government_research_agent.ingestion.source import VISIT_VISA_URL

__all__ = [
    "VISIT_VISA_URL",
    "CleanDocument",
    "DocumentMetadata",
    "FetchError",
    "RawResponse",
    "fetch_url",
    "ingest",
    "parse_html",
    "preserve_raw",
]
