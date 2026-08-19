"""Research Planner: question → objective, evidence requirements, retrieval strategy."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

from uae_government_research_agent.planner.errors import PlanningError
from uae_government_research_agent.planner.groq_client import GroqPlannerClient
from uae_government_research_agent.planner.plan import ResearchPlan
from uae_government_research_agent.planner.prompts import SYSTEM_PROMPT

CompleteFn = Callable[..., str]


def create_plan(
    research_question: str,
    *,
    complete: CompleteFn | None = None,
) -> ResearchPlan:
    """Create a structured research plan. Does not retrieve or answer.

    ``complete`` is the LLM call ``complete(system=..., user=...) -> str``.
    Tests pass a mock. Live use defaults to Groq.
    """
    question = _require_question(research_question)
    llm = complete or GroqPlannerClient().complete
    try:
        raw = llm(system=SYSTEM_PROMPT, user=question)
    except PlanningError:
        raise
    except Exception as exc:
        raise PlanningError("Planner LLM call failed; cannot create a research plan.") from exc
    payload = _parse_json_object(raw)
    return _validate_plan(payload)


def _require_question(research_question: str) -> str:
    if not isinstance(research_question, str):
        raise PlanningError("Research question must be a non-empty string.")
    question = research_question.strip()
    if not question:
        raise PlanningError("Research question must not be empty.")
    return question


def _parse_json_object(raw: str) -> dict[str, Any]:
    if not isinstance(raw, str) or not raw.strip():
        raise PlanningError("Planner returned empty output.")
    text = _strip_code_fence(raw.strip())
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        raise PlanningError("Planner returned output that is not valid JSON.") from exc
    if not isinstance(payload, dict):
        raise PlanningError("Planner returned JSON that is not an object.")
    return payload


def _strip_code_fence(text: str) -> str:
    if not text.startswith("```"):
        return text
    lines = text.splitlines()
    if lines and lines[0].startswith("```"):
        lines = lines[1:]
    if lines and lines[-1].strip() == "```":
        lines = lines[:-1]
    return "\n".join(lines).strip()


def _validate_plan(payload: dict[str, Any]) -> ResearchPlan:
    objective = _require_text_field(payload, "objective")
    strategy = _require_text_field(payload, "retrieval_strategy")
    requirements = payload.get("evidence_requirements")
    if "evidence_requirements" not in payload:
        raise PlanningError("Planner output is missing evidence_requirements.")
    if not isinstance(requirements, list):
        raise PlanningError("Planner output evidence_requirements must be a list.")
    cleaned: list[str] = []
    for item in requirements:
        if not isinstance(item, str):
            raise PlanningError("Planner output evidence_requirements must be a list of strings.")
        entry = " ".join(item.split())
        if entry:
            cleaned.append(entry)
    if not cleaned:
        raise PlanningError("Planner output evidence_requirements must contain meaningful entries.")
    return ResearchPlan(
        objective=objective,
        evidence_requirements=cleaned,
        retrieval_strategy=strategy,
    )


def _require_text_field(payload: dict[str, Any], name: str) -> str:
    if name not in payload:
        raise PlanningError(f"Planner output is missing {name}.")
    value = payload[name]
    if not isinstance(value, str):
        raise PlanningError(f"Planner output {name} must be a string.")
    text = " ".join(value.split())
    if not text:
        raise PlanningError(f"Planner output {name} must not be empty.")
    return text
