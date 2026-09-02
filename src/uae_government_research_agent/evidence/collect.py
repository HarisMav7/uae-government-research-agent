"""Collect evidence from retrieval strategy instructions. Does not rewrite source text."""

from __future__ import annotations

from datetime import datetime

import httpx

from uae_government_research_agent.evidence.errors import EvidenceCollectionError
from uae_government_research_agent.evidence.item import Evidence, EvidenceCollection
from uae_government_research_agent.retrieval.evidence import RetrievedEvidence
from uae_government_research_agent.retrieval.retriever import Retriever
from uae_government_research_agent.strategy.execute import execute_retrieval_plan
from uae_government_research_agent.strategy.plan import RetrievalPlan


def to_evidence(
    retrieved: RetrievedEvidence,
    evidence_requirement: str,
    *,
    retrieval_method: str = "vector",
) -> Evidence:
    """Copy a retrieval hit into an evidence object. Text is not modified."""
    if not isinstance(retrieved, RetrievedEvidence):
        raise EvidenceCollectionError("A RetrievedEvidence hit is required.")
    requirement = _require_requirement(evidence_requirement)
    chunk = retrieved.chunk
    title = chunk.title.strip() if isinstance(chunk.title, str) and chunk.title.strip() else None
    method = retrieval_method.strip() or "vector"
    return Evidence(
        document_id=chunk.source_document_id,
        chunk_id=chunk.chunk_id,
        source_url=chunk.url,
        title=title,
        text=chunk.text,
        score=retrieved.score,
        rank=retrieved.rank,
        evidence_requirement=requirement,
        chunk=chunk,
        retrieval_method=method,
        metadata=retrieved.metadata,
    )


def collect_evidence(
    retriever: Retriever,
    retrieval_plan: RetrievalPlan,
    *,
    client: httpx.Client | None = None,
    retrieved_at: datetime | None = None,
) -> EvidenceCollection:
    """Execute retrieval instructions and attach each hit to its requirement.

    Vector instructions use the existing retriever. MCP instructions use the
    MCP v1 tools and still become ``Evidence`` objects here.
    """
    if not isinstance(retrieval_plan, RetrievalPlan):
        raise EvidenceCollectionError("A RetrievalPlan is required.")
    grouped = execute_retrieval_plan(
        retriever,
        retrieval_plan,
        client=client,
        retrieved_at=retrieved_at,
    )
    items: list[Evidence] = []
    for instruction, hits in grouped:
        for hit in hits:
            items.append(
                to_evidence(
                    hit,
                    instruction.evidence_requirement,
                    retrieval_method=instruction.configuration.method,
                )
            )
    return EvidenceCollection(
        objective=retrieval_plan.objective,
        items=tuple(items),
    )


def _require_requirement(value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise EvidenceCollectionError("Evidence must be associated with an evidence requirement.")
    return " ".join(value.split())
