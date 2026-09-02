"""Bounded additional research and end-to-end orchestration."""

from uae_government_research_agent.research.errors import ResearchLoopError
from uae_government_research_agent.research.loop import DEFAULT_MAX_ROUNDS, conduct_research
from uae_government_research_agent.research.orchestrate import run_research
from uae_government_research_agent.research.outcome import ResearchOutcome
from uae_government_research_agent.research.result import ResearchRun

__all__ = [
    "DEFAULT_MAX_ROUNDS",
    "ResearchLoopError",
    "ResearchOutcome",
    "ResearchRun",
    "conduct_research",
    "run_research",
]
