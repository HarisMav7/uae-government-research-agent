"""Raised when the additional-research loop cannot complete."""


class ResearchLoopError(Exception):
    """Research loop failed; do not treat partial rounds as a finished result."""
