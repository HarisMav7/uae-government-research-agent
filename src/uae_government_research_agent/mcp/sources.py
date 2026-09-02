"""Allowlisted official UAE government URLs for MCP v1.

Phase 1 retrieves the existing Visit Visa hub. No invented APIs or extra
government endpoints are added.
"""

from __future__ import annotations

from uae_government_research_agent.ingestion.source import SOURCE_NAME, VISIT_VISA_URL
from uae_government_research_agent.mcp.errors import McpError

PHASE1_SOURCE_ID = "visit_visa"

OFFICIAL_SOURCES: dict[str, str] = {
    PHASE1_SOURCE_ID: VISIT_VISA_URL,
}

OFFICIAL_SOURCE_URLS = frozenset(OFFICIAL_SOURCES.values())


def resolve_official_url(
    *,
    source_id: str | None = None,
    url: str | None = None,
) -> str:
    """Return an allowlisted official URL. Unknown URLs are rejected."""
    if url is not None:
        requested = url.strip()
        if requested not in OFFICIAL_SOURCE_URLS:
            raise McpError(
                "MCP v1 only retrieves allowlisted official UAE government URLs. "
                f"Rejected: {requested!r}."
            )
        return requested
    key = (source_id or PHASE1_SOURCE_ID).strip()
    if key not in OFFICIAL_SOURCES:
        raise McpError(f"Unknown official source id {key!r}.")
    return OFFICIAL_SOURCES[key]


__all__ = [
    "OFFICIAL_SOURCES",
    "OFFICIAL_SOURCE_URLS",
    "PHASE1_SOURCE_ID",
    "SOURCE_NAME",
    "VISIT_VISA_URL",
    "resolve_official_url",
]
