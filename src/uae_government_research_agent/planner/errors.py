"""Raised when research planning cannot produce a valid plan."""


class PlanningError(Exception):
    """Planning failed; do not proceed to retrieval."""
