"""Raised when sufficiency cannot be assessed."""


class SufficiencyError(Exception):
    """Sufficiency assessment failed; do not treat the result as a decision."""
