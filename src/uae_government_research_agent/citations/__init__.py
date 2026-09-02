"""Deterministic citation validation. Does not retrieve or synthesize."""

from uae_government_research_agent.citations.errors import CitationValidationError
from uae_government_research_agent.citations.result import CitationIssue, CitationValidationResult
from uae_government_research_agent.citations.validate import validate_citations

__all__ = [
    "CitationIssue",
    "CitationValidationError",
    "CitationValidationResult",
    "validate_citations",
]
