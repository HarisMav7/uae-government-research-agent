"""Build ``Chunk`` objects from texts while copying document metadata."""

from __future__ import annotations

from uae_government_research_agent.chunking.chunk import Chunk
from uae_government_research_agent.chunking.ids import make_chunk_id, source_document_id
from uae_government_research_agent.ingestion.document import CleanDocument


def chunks_from_units(
    document: CleanDocument,
    strategy: str,
    units: list[tuple[str, str | None]],
) -> list[Chunk]:
    """``units`` is a list of ``(text, section)`` pairs."""
    doc_id = source_document_id(document)
    chunks: list[Chunk] = []
    index = 0
    for text, section in units:
        cleaned = " ".join(text.split())
        if not cleaned:
            continue
        chunks.append(
            Chunk(
                chunk_id=make_chunk_id(document, strategy, index),
                text=cleaned,
                source=document.metadata.source,
                title=document.metadata.title,
                url=document.metadata.url,
                section=section or None,
                access_time=document.metadata.access_time,
                source_document_id=doc_id,
                strategy=strategy,
            )
        )
        index += 1
    return chunks
