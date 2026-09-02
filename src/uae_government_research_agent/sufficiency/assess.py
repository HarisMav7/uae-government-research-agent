"""Decide whether collected evidence satisfies every research-plan requirement."""

from __future__ import annotations

from uae_government_research_agent.evidence.item import Evidence, EvidenceCollection
from uae_government_research_agent.planner.plan import ResearchPlan
from uae_government_research_agent.sufficiency.errors import SufficiencyError
from uae_government_research_agent.sufficiency.result import SufficiencyResult
from uae_government_research_agent.sufficiency.support import text_supports_requirement


def assess_sufficiency(
    research_plan: ResearchPlan,
    collection: EvidenceCollection,
) -> SufficiencyResult:
    """Conservative, deterministic check. Retrieval scores are ignored."""
    if not isinstance(research_plan, ResearchPlan):
        raise SufficiencyError("A ResearchPlan is required.")
    if not isinstance(collection, EvidenceCollection):
        raise SufficiencyError("An EvidenceCollection is required.")
    requirements = _plan_requirements(research_plan)
    if not requirements:
        raise SufficiencyError("Research plan must contain evidence requirements.")

    satisfied: list[str] = []
    unsatisfied: list[str] = []
    missing: list[str] = []
    supporting_ids: list[str] = []

    for requirement in requirements:
        associated = [
            item
            for item in collection.items
            if item.evidence_requirement == requirement
        ]
        if not associated:
            missing.append(requirement)
            unsatisfied.append(requirement)
            continue
        supporters = [
            item for item in associated if _item_supports(item, requirement)
        ]
        if not supporters:
            unsatisfied.append(requirement)
            continue
        satisfied.append(requirement)
        for item in supporters:
            if item.chunk_id not in supporting_ids:
                supporting_ids.append(item.chunk_id)

    sufficient = not unsatisfied
    return SufficiencyResult(
        sufficient=sufficient,
        satisfied_requirements=tuple(satisfied),
        unsatisfied_requirements=tuple(unsatisfied),
        supporting_evidence_ids=tuple(supporting_ids),
        missing_evidence_requirements=tuple(missing),
        reason=_reason(
            sufficient=sufficient,
            empty=not collection.items,
            missing=missing,
            unsatisfied=unsatisfied,
        ),
    )


def _item_supports(item: Evidence, requirement: str) -> bool:
    return text_supports_requirement(item.text, requirement)


def _plan_requirements(plan: ResearchPlan) -> tuple[str, ...]:
    cleaned: list[str] = []
    for item in plan.evidence_requirements:
        if not isinstance(item, str):
            raise SufficiencyError("Evidence requirements must be strings.")
        text = " ".join(item.split())
        if text:
            cleaned.append(text)
    return tuple(cleaned)


def _reason(
    *,
    sufficient: bool,
    empty: bool,
    missing: list[str],
    unsatisfied: list[str],
) -> str:
    if sufficient:
        return "All evidence requirements are satisfied."
    if empty:
        return "No evidence was collected."
    parts: list[str] = []
    if missing:
        parts.append("Missing evidence for: " + "; ".join(missing) + ".")
    unsupported = [item for item in unsatisfied if item not in missing]
    if unsupported:
        parts.append(
            "Collected evidence does not support: " + "; ".join(unsupported) + "."
        )
    return " ".join(parts) if parts else "Evidence is insufficient."
