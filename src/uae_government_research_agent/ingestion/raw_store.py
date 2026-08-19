"""Write fetched HTML to a local raw file, separate from cleaned output."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

from uae_government_research_agent.ingestion.fetcher import RawResponse


def preserve_raw(
    response: RawResponse,
    directory: Path,
    *,
    access_time: datetime,
) -> Path:
    """Save the raw response bytes under ``directory`` and return the path."""
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / _raw_filename(response.url, access_time)
    path.write_bytes(response.content)
    return path


def _raw_filename(url: str, access_time: datetime) -> str:
    slug = Path(urlparse(url).path.rstrip("/")).name or "source"
    stamp = access_time.strftime("%Y%m%dT%H%M%SZ")
    return f"{slug}-{stamp}.html"
