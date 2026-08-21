"""Chunking strategies. Each class implements the Chunker protocol."""

from __future__ import annotations

from uae_government_research_agent.chunking.assemble import chunks_from_units
from uae_government_research_agent.chunking.chunk import Chunk
from uae_government_research_agent.chunking.errors import ChunkingError
from uae_government_research_agent.chunking.html_structure import (
    StructuredBlock,
    blocks_from_text,
    parse_html_blocks,
)
from uae_government_research_agent.chunking.semantic import SemanticBoundaryDetector
from uae_government_research_agent.chunking.text_units import (
    pack_sentences,
    split_fixed,
    split_paragraphs,
    split_sentences,
)
from uae_government_research_agent.ingestion.document import CleanDocument


def _blocks(document: CleanDocument, html: str | None) -> list[StructuredBlock]:
    if html and html.strip():
        return parse_html_blocks(html)
    return blocks_from_text(document.text)


class FixedLengthChunker:
    name = "fixed_length"

    def __init__(self, *, max_chars: int = 500, overlap: int = 0) -> None:
        self.max_chars = max_chars
        self.overlap = overlap

    def chunk(
        self,
        document: CleanDocument,
        *,
        html: str | None = None,
    ) -> list[Chunk]:
        del html
        try:
            pieces = split_fixed(document.text, self.max_chars, self.overlap)
        except ValueError as exc:
            raise ChunkingError(str(exc)) from exc
        return chunks_from_units(document, self.name, [(piece, None) for piece in pieces])


class SentenceChunker:
    name = "sentence"

    def chunk(
        self,
        document: CleanDocument,
        *,
        html: str | None = None,
    ) -> list[Chunk]:
        del html
        sentences = split_sentences(document.text)
        return chunks_from_units(document, self.name, [(item, None) for item in sentences])


class ParagraphChunker:
    name = "paragraph"

    def chunk(
        self,
        document: CleanDocument,
        *,
        html: str | None = None,
    ) -> list[Chunk]:
        del html
        paragraphs = split_paragraphs(document.text)
        return chunks_from_units(
            document, self.name, [(item, None) for item in paragraphs]
        )


class SemanticChunker:
    name = "semantic"

    def __init__(
        self,
        *,
        boundary_detector: SemanticBoundaryDetector,
        max_chars: int = 800,
    ) -> None:
        self.boundary_detector = boundary_detector
        self.max_chars = max_chars

    def chunk(
        self,
        document: CleanDocument,
        *,
        html: str | None = None,
    ) -> list[Chunk]:
        del html
        sentences = split_sentences(document.text)
        groups = self.boundary_detector.split(sentences)
        units: list[tuple[str, str | None]] = []
        for group in groups:
            packed = pack_sentences(group, self.max_chars)
            units.extend((piece, None) for piece in packed)
        return chunks_from_units(document, self.name, units)


class SectionChunker:
    name = "section"

    def chunk(
        self,
        document: CleanDocument,
        *,
        html: str | None = None,
    ) -> list[Chunk]:
        blocks = _blocks(document, html)
        units: list[tuple[str, str | None]] = []
        current_texts: list[str] = []
        current_section: str | None = None

        def flush() -> None:
            if current_texts:
                units.append((" ".join(current_texts), current_section))
                current_texts.clear()

        for block in blocks:
            if block.kind == "heading":
                flush()
                current_section = block.section or block.text
                continue
            if current_section is None:
                current_section = block.section or None
            elif block.section and block.section != current_section:
                flush()
                current_section = block.section
            current_texts.append(block.text)
        flush()
        return chunks_from_units(document, self.name, units)


class SlidingWindowChunker:
    name = "sliding_window"

    def __init__(self, *, max_chars: int = 400, overlap: int = 80) -> None:
        self.max_chars = max_chars
        self.overlap = overlap

    def chunk(
        self,
        document: CleanDocument,
        *,
        html: str | None = None,
    ) -> list[Chunk]:
        del html
        try:
            pieces = split_fixed(document.text, self.max_chars, self.overlap)
        except ValueError as exc:
            raise ChunkingError(str(exc)) from exc
        return chunks_from_units(document, self.name, [(piece, None) for piece in pieces])


class HybridChunker:
    """Structure-aware blocks, then a character size cap."""

    name = "hybrid"

    def __init__(self, *, max_chars: int = 500) -> None:
        self.max_chars = max_chars

    def chunk(
        self,
        document: CleanDocument,
        *,
        html: str | None = None,
    ) -> list[Chunk]:
        blocks = _blocks(document, html)
        units: list[tuple[str, str | None]] = []
        for block in blocks:
            if block.kind == "heading":
                continue
            section = block.section or None
            if len(block.text) <= self.max_chars:
                units.append((block.text, section))
                continue
            for piece in pack_sentences(split_sentences(block.text), self.max_chars):
                units.append((piece, section))
        if not units and document.text.strip():
            for piece in pack_sentences(split_sentences(document.text), self.max_chars):
                units.append((piece, None))
        return chunks_from_units(document, self.name, units)


class StructuredChunker:
    """Keep tables and lists as coherent units."""

    name = "structured"

    def chunk(
        self,
        document: CleanDocument,
        *,
        html: str | None = None,
    ) -> list[Chunk]:
        if html and html.strip():
            blocks = parse_html_blocks(html)
        else:
            blocks = _structured_from_text(document.text)
        units: list[tuple[str, str | None]] = []
        paragraph_buf: list[str] = []
        paragraph_section: str | None = None

        def flush_paragraphs() -> None:
            if paragraph_buf:
                units.append((" ".join(paragraph_buf), paragraph_section))
                paragraph_buf.clear()

        for block in blocks:
            if block.kind in {"table", "list"}:
                flush_paragraphs()
                units.append((block.text, block.section or None))
            elif block.kind == "heading":
                flush_paragraphs()
                paragraph_section = block.section or block.text
            else:
                if paragraph_section is None:
                    paragraph_section = block.section or None
                paragraph_buf.append(block.text)
        flush_paragraphs()
        return chunks_from_units(document, self.name, units)


class DocumentSpecificChunker:
    """HTML-specific chunking for the current government pages.

    Other document types are not implemented; requesting them fails clearly.
    """

    name = "document_specific"

    def __init__(self, *, document_type: str = "html") -> None:
        self.document_type = document_type

    def chunk(
        self,
        document: CleanDocument,
        *,
        html: str | None = None,
    ) -> list[Chunk]:
        if self.document_type != "html":
            raise ChunkingError(
                f"Document-specific chunking for {self.document_type!r} is not "
                "implemented. Only HTML is supported for the current source."
            )
        if html and html.strip():
            blocks = parse_html_blocks(html)
            units: list[tuple[str, str | None]] = []
            for block in blocks:
                if block.kind == "heading":
                    continue
                units.append((block.text, block.section or None))
            return chunks_from_units(document, self.name, units)
        paragraphs = split_paragraphs(document.text)
        return chunks_from_units(
            document, self.name, [(item, None) for item in paragraphs]
        )


def _structured_from_text(text: str) -> list[StructuredBlock]:
    blocks: list[StructuredBlock] = []
    for paragraph in split_paragraphs(text):
        if " | " in paragraph or "\t" in paragraph:
            blocks.append(StructuredBlock(kind="table", text=paragraph, section=""))
        else:
            blocks.append(StructuredBlock(kind="paragraph", text=paragraph, section=""))
    return blocks
