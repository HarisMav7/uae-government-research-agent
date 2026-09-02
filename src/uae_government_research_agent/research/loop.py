"""Bounded additional research driven by missing evidence requirements."""

from __future__ import annotations

from datetime import datetime

import httpx

from uae_government_research_agent.evidence.collect import collect_evidence
from uae_government_research_agent.evidence.item import EvidenceCollection
from uae_government_research_agent.planner.plan import ResearchPlan
from uae_government_research_agent.research.errors import ResearchLoopError
from uae_government_research_agent.research.result import ResearchRun
from uae_government_research_agent.retrieval.retriever import Retriever
from uae_government_research_agent.strategy.compiler import create_retrieval_plan
from uae_government_research_agent.sufficiency.assess import assess_sufficiency

DEFAULT_MAX_ROUNDS = 2


def conduct_research(
    research_plan: ResearchPlan,
    retriever: Retriever,
    *,
    max_rounds: int = DEFAULT_MAX_ROUNDS,
    client: httpx.Client | None = None,
    retrieved_at: datetime | None = None,
) -> ResearchRun:
    """Collect evidence, and if requirements are missing, retrieve those only.

    Round 1 uses the full research plan. Later rounds query only
    ``missing_evidence_requirements``. Previous evidence is kept. Stops when
    sufficient, when nothing is missing, or when ``max_rounds`` is reached.
    """
    if not isinstance(research_plan, ResearchPlan):
        raise ResearchLoopError("A ResearchPlan is required.")
    if max_rounds < 1:
        raise ResearchLoopError("max_rounds must be >= 1.")

    retrieval_plan = create_retrieval_plan(research_plan)
    collection = collect_evidence(
        retriever,
        retrieval_plan,
        client=client,
        retrieved_at=retrieved_at,
    )
    sufficiency = assess_sufficiency(research_plan, collection)
    rounds = 1

    while (
        not sufficiency.sufficient
        and sufficiency.missing_evidence_requirements
        and rounds < max_rounds
    ):
        follow_up = ResearchPlan(
            objective=research_plan.objective,
            evidence_requirements=list(sufficiency.missing_evidence_requirements),
            retrieval_strategy=research_plan.retrieval_strategy,
        )
        extra_plan = create_retrieval_plan(follow_up)
        extra = collect_evidence(
            retriever,
            extra_plan,
            client=client,
            retrieved_at=retrieved_at,
        )
        collection = _merge_collections(collection, extra)
        sufficiency = assess_sufficiency(research_plan, collection)
        rounds += 1

    return ResearchRun(
        collection=collection,
        sufficiency=sufficiency,
        rounds=rounds,
        additional_research_rounds=rounds - 1,
        max_rounds=max_rounds,
    )


def _merge_collections(
    previous: EvidenceCollection,
    extra: EvidenceCollection,
) -> EvidenceCollection:
    seen = {
        (item.chunk_id, item.evidence_requirement) for item in previous.items
    }
    merged = list(previous.items)
    for item in extra.items:
        key = (item.chunk_id, item.evidence_requirement)
        if key in seen:
            continue
        merged.append(item)
        seen.add(key)
    return EvidenceCollection(objective=previous.objective, items=tuple(merged))
