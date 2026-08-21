"""Raised when the retrieval experiment cannot complete."""


class ExperimentError(Exception):
    """Experiment failed; do not treat partial configuration output as a result."""
