"""Clean document representation produced by ingestion."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


@dataclass(frozen=True)
class DocumentMetadata:
    source: str
    title: str
    url: str
    access_time: datetime


@dataclass(frozen=True)
class CleanDocument:
    text: str
    metadata: DocumentMetadata
    raw_path: Path | None = None
