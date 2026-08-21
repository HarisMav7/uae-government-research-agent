"""Select a chunking strategy by name."""

from __future__ import annotations

from uae_government_research_agent.chunking.chunk import Chunk
from uae_government_research_agent.chunking.errors import ChunkingError
from uae_government_research_agent.chunking.semantic import (
    LexicalOverlapBoundaryDetector,
    SemanticBoundaryDetector,
)
from uae_government_research_agent.chunking.strategies import (
    DocumentSpecificChunker,
    FixedLengthChunker,
    HybridChunker,
    ParagraphChunker,
    SectionChunker,
    SemanticChunker,
    SentenceChunker,
    SlidingWindowChunker,
    StructuredChunker,
)
from uae_government_research_agent.ingestion.document import CleanDocument

STRATEGY_NAMES = (
    "fixed_length",
    "sentence",
    "paragraph",
    "semantic",
    "section",
    "sliding_window",
    "hybrid",
    "structured",
    "document_specific",
)


def chunk_document(
    document: CleanDocument,
    strategy: str = "paragraph",
    *,
    html: str | None = None,
    max_chars: int = 500,
    overlap: int = 0,
    document_type: str = "html",
    semantic_detector: SemanticBoundaryDetector | None = None,
) -> list[Chunk]:
    """Chunk ``document`` with an independently selectable strategy."""
    name = strategy.strip().lower()
    chunker = _build_chunker(
        name,
        max_chars=max_chars,
        overlap=overlap,
        document_type=document_type,
        semantic_detector=semantic_detector,
    )
    return chunker.chunk(document, html=html)


def _build_chunker(
    name: str,
    *,
    max_chars: int,
    overlap: int,
    document_type: str,
    semantic_detector: SemanticBoundaryDetector | None,
):
    if name == "fixed_length":
        return FixedLengthChunker(max_chars=max_chars, overlap=overlap)
    if name == "sentence":
        return SentenceChunker()
    if name == "paragraph":
        return ParagraphChunker()
    if name == "semantic":
        detector = semantic_detector or LexicalOverlapBoundaryDetector()
        return SemanticChunker(boundary_detector=detector, max_chars=max_chars)
    if name == "section":
        return SectionChunker()
    if name == "sliding_window":
        window_overlap = overlap if overlap > 0 else min(80, max(0, max_chars // 5))
        return SlidingWindowChunker(max_chars=max_chars, overlap=window_overlap)
    if name == "hybrid":
        return HybridChunker(max_chars=max_chars)
    if name == "structured":
        return StructuredChunker()
    if name == "document_specific":
        return DocumentSpecificChunker(document_type=document_type)
    raise ChunkingError(
        f"Unknown chunking strategy {name!r}. "
        f"Available strategies: {', '.join(STRATEGY_NAMES)}"
    )
