"""Validate that synthesized statements are grounded in cited evidence."""

from __future__ import annotations

from uae_government_research_agent.citations.errors import CitationValidationError
from uae_government_research_agent.citations.result import CitationIssue, CitationValidationResult
from uae_government_research_agent.evidence.item import EvidenceCollection
from uae_government_research_agent.sufficiency.support import text_supports_requirement
from uae_government_research_agent.synthesis.result import SynthesizedAnswer


def validate_citations(
    answer: SynthesizedAnswer,
    collection: EvidenceCollection,
) -> CitationValidationResult:
    """Check statement-to-evidence references. Does not retrieve or call an LLM."""
    if not isinstance(answer, SynthesizedAnswer):
        raise CitationValidationError("A SynthesizedAnswer is required.")
    if not isinstance(collection, EvidenceCollection):
        raise CitationValidationError("An EvidenceCollection is required.")
    if not answer.statements:
        raise CitationValidationError("Synthesized answer has no statements to validate.")

    by_id = {item.chunk_id: item for item in collection.items}
    issues: list[CitationIssue] = []
    unknown: list[str] = []

    for statement in answer.statements:
        if not statement.evidence_ids:
            issues.append(
                CitationIssue(
                    statement=statement.text,
                    evidence_ids=(),
                    reason="Statement cites no evidence_ids.",
                )
            )
            continue
        missing = [eid for eid in statement.evidence_ids if eid not in by_id]
        unsupported = [
            eid
            for eid in statement.evidence_ids
            if eid in by_id and not text_supports_requirement(by_id[eid].text, statement.text)
        ]
        for eid in missing:
            if eid not in unknown:
                unknown.append(eid)
        if missing:
            issues.append(
                CitationIssue(
                    statement=statement.text,
                    evidence_ids=statement.evidence_ids,
                    reason="Statement cites unknown evidence_id values.",
                )
            )
            continue
        if unsupported:
            issues.append(
                CitationIssue(
                    statement=statement.text,
                    evidence_ids=tuple(unsupported),
                    reason="Cited evidence does not support the statement.",
                )
            )

    url_issue = _source_url_mismatch(answer, by_id)
    if url_issue is not None:
        issues.append(url_issue)

    valid = not issues and not unknown
    return CitationValidationResult(
        valid=valid,
        issues=tuple(issues),
        unknown_evidence_ids=tuple(unknown),
        reason=_reason(valid, unknown, issues),
    )


def _source_url_mismatch(
    answer: SynthesizedAnswer,
    by_id: dict[str, object],
) -> CitationIssue | None:
    expected: list[str] = []
    for evidence_id in answer.cited_evidence_ids:
        item = by_id.get(evidence_id)
        if item is None:
            continue
        if item.source_url and item.source_url not in expected:
            expected.append(item.source_url)
    if tuple(expected) == answer.cited_source_urls:
        return None
    return CitationIssue(
        statement="",
        evidence_ids=answer.cited_evidence_ids,
        reason="cited_source_urls do not match the cited evidence.",
    )


def _reason(valid: bool, unknown: list[str], issues: list[CitationIssue]) -> str:
    if valid:
        return "Every statement is supported by its cited evidence."
    if unknown:
        return "One or more statements cite evidence identifiers that were not collected."
    if any("does not support" in issue.reason for issue in issues):
        return "One or more statements are not supported by the cited evidence text."
    return "Citation validation failed."
