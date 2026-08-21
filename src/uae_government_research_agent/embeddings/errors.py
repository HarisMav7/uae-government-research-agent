"""Raised when embedding cannot be produced."""


class EmbeddingError(Exception):
    """Embedding failed; do not proceed to retrieval with these vectors."""
