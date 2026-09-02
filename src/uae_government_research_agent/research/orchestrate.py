"""Connect planner, research loop, synthesis, and citation validation."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime

import httpx

from uae_government_research_agent.citations.validate import validate_citations
from uae_government_research_agent.planner.plan import ResearchPlan
from uae_government_research_agent.planner.planner import create_plan
from uae_government_research_agent.research.errors import ResearchLoopError
from uae_government_research_agent.research.loop import DEFAULT_MAX_ROUNDS, conduct_research
from uae_government_research_agent.research.outcome import ResearchOutcome
from uae_government_research_agent.retrieval.retriever import Retriever
from uae_government_research_agent.synthesis.synthesize import synthesize_answer

CompleteFn = Callable[..., str]


def run_research(
    retriever: Retriever,
    *,
    research_question: str | None = None,
    research_plan: ResearchPlan | None = None,
    plan_complete: CompleteFn | None = None,
    synthesize_complete: CompleteFn | None = None,
    max_rounds: int = DEFAULT_MAX_ROUNDS,
    client: httpx.Client | None = None,
    retrieved_at: datetime | None = None,
) -> ResearchOutcome:
    """Run the evidence-aware pipeline. Synthesis runs only if evidence is sufficient."""
    if research_plan is None and research_question is None:
        raise ResearchLoopError("A research question or ResearchPlan is required.")
    if research_plan is not None and not isinstance(research_plan, ResearchPlan):
        raise ResearchLoopError("A ResearchPlan is required.")

    plan = research_plan or create_plan(research_question, complete=plan_complete)
    run = conduct_research(
        plan,
        retriever,
        max_rounds=max_rounds,
        client=client,
        retrieved_at=retrieved_at,
    )

    if not run.sufficiency.sufficient:
        return ResearchOutcome(
            question=research_question,
            plan=plan,
            run=run,
            synthesized=None,
            citations=None,
            published=False,
            answer=None,
            cited_evidence_ids=(),
            cited_source_urls=(),
            reason=run.sufficiency.reason,
        )

    synthesized = synthesize_answer(plan, run.collection, complete=synthesize_complete)
    citations = validate_citations(synthesized, run.collection)
    if not citations.valid:
        return ResearchOutcome(
            question=research_question,
            plan=plan,
            run=run,
            synthesized=synthesized,
            citations=citations,
            published=False,
            answer=None,
            cited_evidence_ids=synthesized.cited_evidence_ids,
            cited_source_urls=synthesized.cited_source_urls,
            reason=citations.reason,
        )

    return ResearchOutcome(
        question=research_question,
        plan=plan,
        run=run,
        synthesized=synthesized,
        citations=citations,
        published=True,
        answer=synthesized.answer,
        cited_evidence_ids=synthesized.cited_evidence_ids,
        cited_source_urls=synthesized.cited_source_urls,
        reason=citations.reason,
    )
