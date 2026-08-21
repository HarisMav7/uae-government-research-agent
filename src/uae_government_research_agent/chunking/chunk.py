"""Common chunk representation for the retrieval layer."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    text: str
    source: str
    title: str
    url: str
    section: str | None
    access_time: datetime
    source_document_id: str
    strategy: str
