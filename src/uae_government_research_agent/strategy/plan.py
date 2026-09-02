"""Structured retrieval instructions produced from a research plan."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RetrievalConfiguration:
    """How to retrieve. Uses existing chunking, embedding, and vector retrieval."""

    method: str
    chunking_strategy: str
    embedding_provider: str
    k: int


@dataclass(frozen=True)
class RetrievalInstruction:
    """One retrieval request for a single evidence requirement."""

    evidence_requirement: str
    query: str
    configuration: RetrievalConfiguration


@dataclass(frozen=True)
class RetrievalPlan:
    """Planner output compiled into executable retrieval instructions."""

    objective: str
    instructions: tuple[RetrievalInstruction, ...]
    configuration: RetrievalConfiguration
    planner_retrieval_strategy: str
