"""Synthesize a grounded answer from a research plan and collected evidence."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

from uae_government_research_agent.evidence.item import EvidenceCollection
from uae_government_research_agent.planner.errors import PlanningError
from uae_government_research_agent.planner.groq_client import GroqPlannerClient
from uae_government_research_agent.planner.plan import ResearchPlan
from uae_government_research_agent.synthesis.errors import SynthesisError
from uae_government_research_agent.synthesis.prompts import SYSTEM_PROMPT
from uae_government_research_agent.synthesis.result import GroundedStatement, SynthesizedAnswer

CompleteFn = Callable[..., str]


def synthesize_answer(
    research_plan: ResearchPlan,
    collection: EvidenceCollection,
    *,
    complete: CompleteFn | None = None,
) -> SynthesizedAnswer:
    """Produce a grounded answer from supplied evidence. Does not retrieve.

    ``complete`` is the LLM call ``complete(system=..., user=...) -> str``.
    Tests pass a mock. Live use defaults to Groq via HTTPX.
    """
    if not isinstance(research_plan, ResearchPlan):
        raise SynthesisError("A ResearchPlan is required.")
    if not isinstance(collection, EvidenceCollection):
        raise SynthesisError("An EvidenceCollection is required.")
    if not collection.items:
        raise SynthesisError("No evidence was collected; cannot synthesize an answer.")

    catalog = _evidence_catalog(collection)
    known_ids = {item.chunk_id for item in collection.items}
    user_message = _user_message(research_plan, catalog)
    llm = complete or _groq_complete
    try:
        raw = llm(system=SYSTEM_PROMPT, user=user_message)
    except SynthesisError:
        raise
    except PlanningError as exc:
        raise SynthesisError("Synthesis LLM call failed; cannot produce an answer.") from exc
    except Exception as exc:
        raise SynthesisError("Synthesis LLM call failed; cannot produce an answer.") from exc

    payload = _parse_json_object(raw)
    return _validate_answer(payload, collection, known_ids)


def _groq_complete(*, system: str, user: str) -> str:
    return GroqPlannerClient().complete(system=system, user=user)


def _evidence_catalog(collection: EvidenceCollection) -> list[dict[str, str | None]]:
    catalog: list[dict[str, str | None]] = []
    for item in collection.items:
        catalog.append(
            {
                "evidence_id": item.chunk_id,
                "source_url": item.source_url,
                "title": item.title,
                "evidence_requirement": item.evidence_requirement,
                "text": item.text,
            }
        )
    return catalog


def _user_message(plan: ResearchPlan, catalog: list[dict[str, str | None]]) -> str:
    payload = {
        "objective": plan.objective,
        "evidence_requirements": list(plan.evidence_requirements),
        "evidence": catalog,
    }
    return json.dumps(payload, ensure_ascii=False)


def _parse_json_object(raw: str) -> dict[str, Any]:
    if not isinstance(raw, str) or not raw.strip():
        raise SynthesisError("Synthesizer returned empty output.")
    text = _strip_code_fence(raw.strip())
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        raise SynthesisError("Synthesizer returned output that is not valid JSON.") from exc
    if not isinstance(payload, dict):
        raise SynthesisError("Synthesizer returned JSON that is not an object.")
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


def _validate_answer(
    payload: dict[str, Any],
    collection: EvidenceCollection,
    known_ids: set[str],
) -> SynthesizedAnswer:
    answer = _require_text_field(payload, "answer")
    raw_statements = payload.get("statements")
    if "statements" not in payload:
        raise SynthesisError("Synthesizer output is missing statements.")
    if not isinstance(raw_statements, list) or not raw_statements:
        raise SynthesisError("Synthesizer output statements must be a non-empty list.")

    statements: list[GroundedStatement] = []
    cited_ids: list[str] = []
    by_id = {item.chunk_id: item for item in collection.items}
    for entry in raw_statements:
        if not isinstance(entry, dict):
            raise SynthesisError("Each statement must be an object.")
        text = _require_statement_text(entry)
        ids = _require_evidence_ids(entry.get("evidence_ids"), known_ids)
        statements.append(GroundedStatement(text=text, evidence_ids=ids))
        for evidence_id in ids:
            if evidence_id not in cited_ids:
                cited_ids.append(evidence_id)

    cited_urls: list[str] = []
    for evidence_id in cited_ids:
        item = by_id[evidence_id]
        if item.source_url and item.source_url not in cited_urls:
            cited_urls.append(item.source_url)

    return SynthesizedAnswer(
        answer=answer,
        statements=tuple(statements),
        cited_evidence_ids=tuple(cited_ids),
        cited_source_urls=tuple(cited_urls),
    )


def _require_statement_text(entry: dict[str, Any]) -> str:
    value = entry.get("text")
    if not isinstance(value, str):
        raise SynthesisError("Each statement text must be a string.")
    text = " ".join(value.split())
    if not text:
        raise SynthesisError("Each statement text must not be empty.")
    return text


def _require_evidence_ids(value: object, known_ids: set[str]) -> tuple[str, ...]:
    if not isinstance(value, list) or not value:
        raise SynthesisError("Each statement must cite one or more evidence_ids.")
    cleaned: list[str] = []
    for item in value:
        if not isinstance(item, str) or not item.strip():
            raise SynthesisError("evidence_ids must be non-empty strings.")
        evidence_id = item.strip()
        if evidence_id not in known_ids:
            raise SynthesisError(
                f"Statement cites unknown evidence_id {evidence_id!r}."
            )
        if evidence_id not in cleaned:
            cleaned.append(evidence_id)
    return tuple(cleaned)


def _require_text_field(payload: dict[str, Any], name: str) -> str:
    if name not in payload:
        raise SynthesisError(f"Synthesizer output is missing {name}.")
    value = payload[name]
    if not isinstance(value, str):
        raise SynthesisError(f"Synthesizer output {name} must be a string.")
    text = " ".join(value.split())
    if not text:
        raise SynthesisError(f"Synthesizer output {name} must not be empty.")
    return text
