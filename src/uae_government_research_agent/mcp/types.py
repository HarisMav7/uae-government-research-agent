"""MCP v1 tool results with provenance for Evidence Collection."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class StructuredValue:
    """A value extracted from official page text, not invented."""

    label: str
    value: str
    unit: str | None = None


@dataclass(frozen=True)
class CalculationRecord:
    """Deterministic arithmetic or comparison. No LLM is involved."""

    left: str
    right: str
    operator: str
    result: str
    expression: str


@dataclass(frozen=True)
class McpToolResult:
    """One MCP tool response, convertible into retrieval hits."""

    tool_name: str
    source_url: str
    source_title: str | None
    retrieved_at: datetime
    content: str
    passages: tuple[str, ...]
    structured_values: tuple[StructuredValue, ...] = ()
    calculation: CalculationRecord | None = None
    metadata: tuple[tuple[str, str], ...] = ()
