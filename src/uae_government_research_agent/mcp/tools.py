"""MCP v1 tools: official fetch, structured extract, deterministic calculation."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

import httpx

from uae_government_research_agent.ingestion.fetcher import FetchError, fetch_url
from uae_government_research_agent.ingestion.parse import parse_html
from uae_government_research_agent.mcp.calculate import run_calculation
from uae_government_research_agent.mcp.errors import McpError
from uae_government_research_agent.mcp.extract import extract_structured_values
from uae_government_research_agent.mcp.passages import select_passages
from uae_government_research_agent.mcp.select import (
    TOOL_COMPARE,
    TOOL_RETRIEVE,
    TOOL_STRUCTURED,
)
from uae_government_research_agent.mcp.sources import SOURCE_NAME, resolve_official_url
from uae_government_research_agent.mcp.types import McpToolResult, StructuredValue

IMPLEMENTED_TOOLS = (TOOL_RETRIEVE, TOOL_STRUCTURED, TOOL_COMPARE)


@dataclass(frozen=True)
class _OfficialPage:
    url: str
    title: str | None
    text: str
    retrieved_at: datetime


def call_tool(
    name: str,
    arguments: dict[str, object] | None = None,
    *,
    client: httpx.Client | None = None,
    retrieved_at: datetime | None = None,
) -> McpToolResult:
    """Dispatch an MCP v1 tool. Unknown tools are rejected."""
    args = dict(arguments or {})
    if name == TOOL_RETRIEVE:
        return retrieve_official_information(
            args, client=client, retrieved_at=retrieved_at
        )
    if name == TOOL_STRUCTURED:
        return extract_structured_official_values(
            args, client=client, retrieved_at=retrieved_at
        )
    if name == TOOL_COMPARE:
        return compare_values(args, retrieved_at=retrieved_at)
    raise McpError(f"Unknown MCP tool {name!r}.")


def retrieve_official_information(
    arguments: dict[str, object],
    *,
    client: httpx.Client | None = None,
    retrieved_at: datetime | None = None,
) -> McpToolResult:
    """Fetch current text from the allowlisted UAE Visit Visa page."""
    page = _fetch_official_page(arguments, client=client, retrieved_at=retrieved_at)
    query = _text_arg(arguments, "query")
    k = _k_arg(arguments)
    passages = select_passages(page.text, query or page.text, k)
    content = "\n".join(passages) if passages else page.text
    return McpToolResult(
        tool_name=TOOL_RETRIEVE,
        source_url=page.url,
        source_title=page.title,
        retrieved_at=page.retrieved_at,
        content=content,
        passages=passages,
        metadata=(
            ("source", SOURCE_NAME),
            ("tool", TOOL_RETRIEVE),
        ),
    )


def extract_structured_official_values(
    arguments: dict[str, object],
    *,
    client: httpx.Client | None = None,
    retrieved_at: datetime | None = None,
) -> McpToolResult:
    """Fetch the official page and extract labeled values that appear in it."""
    page = _fetch_official_page(arguments, client=client, retrieved_at=retrieved_at)
    values = extract_structured_values(page.text)
    content = _format_structured(values, page.text)
    return McpToolResult(
        tool_name=TOOL_STRUCTURED,
        source_url=page.url,
        source_title=page.title,
        retrieved_at=page.retrieved_at,
        content=content,
        passages=(content,),
        structured_values=values,
        metadata=(
            ("source", SOURCE_NAME),
            ("tool", TOOL_STRUCTURED),
            ("value_count", str(len(values))),
        ),
    )


def compare_values(
    arguments: dict[str, object],
    *,
    retrieved_at: datetime | None = None,
) -> McpToolResult:
    """Compare or calculate numbers from the query. The LLM is not used."""
    query = _text_arg(arguments, "query")
    if not query:
        raise McpError("compare_values requires a query containing two numbers.")
    record = run_calculation(query)
    accessed = _timestamp(retrieved_at)
    content = (
        f"Deterministic calculation for: {query}\n"
        f"Expression: {record.expression}\n"
        f"Operator: {record.operator}\n"
        f"Left: {record.left}\n"
        f"Right: {record.right}\n"
        f"Result: {record.result}"
    )
    return McpToolResult(
        tool_name=TOOL_COMPARE,
        source_url="",
        source_title="Deterministic MCP calculation",
        retrieved_at=accessed,
        content=content,
        passages=(content,),
        calculation=record,
        metadata=(
            ("tool", TOOL_COMPARE),
            ("operator", record.operator),
            ("expression", record.expression),
            ("result", record.result),
            ("left", record.left),
            ("right", record.right),
        ),
    )


def _fetch_official_page(
    arguments: dict[str, object],
    *,
    client: httpx.Client | None,
    retrieved_at: datetime | None,
) -> _OfficialPage:
    source_id = _text_arg(arguments, "source_id") or None
    url_arg = _text_arg(arguments, "url") or None
    url = resolve_official_url(source_id=source_id, url=url_arg)
    try:
        raw = fetch_url(url, client=client)
    except FetchError as exc:
        raise McpError(f"Official source retrieval failed: {exc}") from exc
    parsed = parse_html(raw.text, base_url=raw.url)
    return _OfficialPage(
        url=raw.url,
        title=parsed.title or None,
        text=parsed.text,
        retrieved_at=_timestamp(retrieved_at),
    )


def _format_structured(values: tuple[StructuredValue, ...], page_text: str) -> str:
    if not values:
        return "No structured values were present in the official source text."
    lines = ["Structured values extracted from the official source:"]
    for item in values:
        unit = f" {item.unit}" if item.unit else ""
        lines.append(f"{item.label}: {item.value}{unit}")
    lines.append("Source text:")
    lines.append(page_text)
    return "\n".join(lines)


def _timestamp(retrieved_at: datetime | None) -> datetime:
    accessed = retrieved_at or datetime.now(timezone.utc)
    if accessed.tzinfo is None:
        return accessed.replace(tzinfo=timezone.utc)
    return accessed


def _text_arg(arguments: dict[str, object], key: str) -> str:
    value = arguments.get(key)
    if value is None:
        return ""
    if not isinstance(value, str):
        raise McpError(f"MCP argument {key!r} must be a string.")
    return " ".join(value.split())


def _k_arg(arguments: dict[str, object]) -> int:
    value = arguments.get("k", 5)
    if not isinstance(value, int) or isinstance(value, bool) or value < 1:
        raise McpError("k must be an integer >= 1.")
    return value
