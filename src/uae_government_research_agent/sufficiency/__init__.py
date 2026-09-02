"""Deterministic evidence sufficiency over collected retrieval results."""

from uae_government_research_agent.sufficiency.assess import assess_sufficiency
from uae_government_research_agent.sufficiency.errors import SufficiencyError
from uae_government_research_agent.sufficiency.result import SufficiencyResult

__all__ = [
    "SufficiencyError",
    "SufficiencyResult",
    "assess_sufficiency",
]
