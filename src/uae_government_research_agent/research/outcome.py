"""End-to-end research outcome after sufficiency, synthesis, and citations."""

from __future__ import annotations

from dataclasses import dataclass

from uae_government_research_agent.citations.result import CitationValidationResult
from uae_government_research_agent.planner.plan import ResearchPlan
from uae_government_research_agent.research.result import ResearchRun
from uae_government_research_agent.synthesis.result import SynthesizedAnswer


@dataclass(frozen=True)
class ResearchOutcome:
    """Published answer is set only when evidence is sufficient and citations are valid."""

    question: str | None
    plan: ResearchPlan
    run: ResearchRun
    synthesized: SynthesizedAnswer | None
    citations: CitationValidationResult | None
    published: bool
    answer: str | None
    cited_evidence_ids: tuple[str, ...]
    cited_source_urls: tuple[str, ...]
    reason: str
