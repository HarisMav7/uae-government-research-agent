"""Structured research plan produced by the Research Planner."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ResearchPlan:
    objective: str
    evidence_requirements: list[str]
    retrieval_strategy: str
