"""Raised when evidence cannot be collected from retrieval results."""


class EvidenceCollectionError(Exception):
    """Evidence collection failed; do not treat output as supporting evidence."""
