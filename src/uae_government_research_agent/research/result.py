"""Outcome of the bounded additional-research loop."""

from __future__ import annotations

from dataclasses import dataclass

from uae_government_research_agent.evidence.item import EvidenceCollection
from uae_government_research_agent.sufficiency.result import SufficiencyResult


@dataclass(frozen=True)
class ResearchRun:
    collection: EvidenceCollection
    sufficiency: SufficiencyResult
    rounds: int
    additional_research_rounds: int
    max_rounds: int
