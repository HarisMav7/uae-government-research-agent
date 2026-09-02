"""Outcome of statement-to-evidence citation checks."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CitationIssue:
    """One statement whose cited evidence does not support the claim."""

    statement: str
    evidence_ids: tuple[str, ...]
    reason: str


@dataclass(frozen=True)
class CitationValidationResult:
    """Deterministic check that each statement is backed by its cited passages."""

    valid: bool
    issues: tuple[CitationIssue, ...]
    unknown_evidence_ids: tuple[str, ...]
    reason: str
