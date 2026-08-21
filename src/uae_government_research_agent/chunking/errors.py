"""Raised when chunking cannot produce a valid result."""


class ChunkingError(Exception):
    """Chunking failed; do not proceed to retrieval with these chunks."""
