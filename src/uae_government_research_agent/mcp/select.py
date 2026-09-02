"""Deterministic Vector vs MCP method selection. No LLM."""

from __future__ import annotations

METHOD_VECTOR = "vector"
METHOD_MCP = "mcp"

_CALC_MARKERS = (
    "calculate",
    "calculation",
    "compare",
    "comparison",
    "greater than",
    "less than",
    "difference between",
    "sum of",
    "subtract",
    "multiplied",
    "divided by",
)

_LIVE_MARKERS = (
    "current information",
    "currently published",
    "latest official",
    "live official",
    "up-to-date",
    "up to date",
)

_STRUCTURED_MARKERS = (
    "structured value",
    "structured values",
    "numeric value",
    "extract values",
    "extracted values",
)

TOOL_RETRIEVE = "retrieve_official_information"
TOOL_STRUCTURED = "extract_structured_values"
TOOL_COMPARE = "compare_values"


def select_retrieval_method(requirement: str) -> str:
    """Choose MCP for live/structured/calculation needs; otherwise vector."""
    text = " ".join(requirement.lower().split())
    if _matches(text, _CALC_MARKERS) or _matches(text, _LIVE_MARKERS) or _matches(
        text, _STRUCTURED_MARKERS
    ):
        return METHOD_MCP
    return METHOD_VECTOR


def select_mcp_tool(requirement: str) -> str:
    """Choose the MCP tool for a requirement already routed to MCP."""
    text = " ".join(requirement.lower().split())
    if _matches(text, _CALC_MARKERS):
        return TOOL_COMPARE
    if _matches(text, _STRUCTURED_MARKERS):
        return TOOL_STRUCTURED
    return TOOL_RETRIEVE


def _matches(text: str, markers: tuple[str, ...]) -> bool:
    return any(marker in text for marker in markers)
