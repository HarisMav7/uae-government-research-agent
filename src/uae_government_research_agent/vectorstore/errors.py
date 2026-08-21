"""Raised when the vector store cannot complete an operation."""


class VectorStoreError(Exception):
    """Vector store failed; do not treat results as retrieved evidence."""
