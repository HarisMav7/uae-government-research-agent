"""Run fetch, raw preservation, and parse for one source URL."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import httpx

from uae_government_research_agent.ingestion.document import (
    CleanDocument,
    DocumentMetadata,
)
from uae_government_research_agent.ingestion.fetcher import fetch_url
from uae_government_research_agent.ingestion.parse import parse_html
from uae_government_research_agent.ingestion.raw_store import preserve_raw
from uae_government_research_agent.ingestion.source import SOURCE_NAME, VISIT_VISA_URL


def ingest(
    url: str = VISIT_VISA_URL,
    *,
    raw_dir: Path,
    client: httpx.Client | None = None,
    access_time: datetime | None = None,
) -> CleanDocument:
    """Fetch one URL, keep the raw HTML, and return a clean document."""
    retrieved_at = access_time or datetime.now(timezone.utc)
    if retrieved_at.tzinfo is None:
        retrieved_at = retrieved_at.replace(tzinfo=timezone.utc)

    raw = fetch_url(url, client=client)
    raw_path = preserve_raw(raw, raw_dir, access_time=retrieved_at)
    parsed = parse_html(raw.text, base_url=raw.url)
    title = parsed.title or url
    return CleanDocument(
        text=parsed.text,
        metadata=DocumentMetadata(
            source=SOURCE_NAME,
            title=title,
            url=raw.url,
            access_time=retrieved_at,
        ),
        raw_path=raw_path,
    )
