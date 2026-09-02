"""Structured sufficiency judgment for a research plan."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SufficiencyResult:
    sufficient: bool
    satisfied_requirements: tuple[str, ...]
    unsatisfied_requirements: tuple[str, ...]
    supporting_evidence_ids: tuple[str, ...]
    missing_evidence_requirements: tuple[str, ...]
    reason: str
