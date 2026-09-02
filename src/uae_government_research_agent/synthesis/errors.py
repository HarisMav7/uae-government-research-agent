"""Raised when an evidence-grounded answer cannot be produced."""


class SynthesisError(Exception):
    """Synthesis failed; do not treat output as a grounded answer."""
