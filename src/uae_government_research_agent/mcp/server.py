"""Official Model Context Protocol server wrapping the in-process MCP tools.

The research pipeline still calls ``call_tool`` / ``execute_mcp_instruction``.
This server exposes the same functions over MCP so hosts can list and invoke
them through the protocol. Tool logic is not duplicated.
"""

from __future__ import annotations

from datetime import datetime

import httpx
from mcp.server.fastmcp import FastMCP

from uae_government_research_agent.mcp.payload import tool_result_to_payload
from uae_government_research_agent.mcp.select import (
    TOOL_COMPARE,
    TOOL_RETRIEVE,
    TOOL_STRUCTURED,
)
from uae_government_research_agent.mcp.tools import call_tool

SERVER_NAME = "uae-government-research-agent"
SERVER_INSTRUCTIONS = (
    "Retrieve current official UAE Visit Visa information, extract structured "
    "values that appear on that page, and run deterministic numeric "
    "comparisons. Sources are allowlisted. No LLM is used."
)


def create_mcp_server(
    *,
    client: httpx.Client | None = None,
    retrieved_at: datetime | None = None,
) -> FastMCP:
    """Build a FastMCP server whose tools delegate to ``call_tool``."""
    server = FastMCP(name=SERVER_NAME, instructions=SERVER_INSTRUCTIONS)

    @server.tool(
        name=TOOL_RETRIEVE,
        description=(
            "Fetch current text from the allowlisted official UAE Visit Visa "
            "page. Optional url must be that allowlisted source."
        ),
    )
    def retrieve_official_information(
        query: str = "",
        k: int = 5,
        url: str | None = None,
        source_id: str | None = None,
    ) -> dict[str, object]:
        arguments: dict[str, object] = {"query": query, "k": k}
        if url:
            arguments["url"] = url
        if source_id:
            arguments["source_id"] = source_id
        result = call_tool(
            TOOL_RETRIEVE,
            arguments,
            client=client,
            retrieved_at=retrieved_at,
        )
        return tool_result_to_payload(result)

    @server.tool(
        name=TOOL_STRUCTURED,
        description=(
            "Extract durations, amounts, and short visit-visa category labels "
            "that actually appear on the allowlisted official Visit Visa page."
        ),
    )
    def extract_structured_values(
        query: str = "",
        url: str | None = None,
        source_id: str | None = None,
    ) -> dict[str, object]:
        arguments: dict[str, object] = {"query": query}
        if url:
            arguments["url"] = url
        if source_id:
            arguments["source_id"] = source_id
        result = call_tool(
            TOOL_STRUCTURED,
            arguments,
            client=client,
            retrieved_at=retrieved_at,
        )
        return tool_result_to_payload(result)

    @server.tool(
        name=TOOL_COMPARE,
        description=(
            "Compare or calculate numbers from the query text. Arithmetic is "
            "deterministic. An LLM is not used."
        ),
    )
    def compare_values(query: str) -> dict[str, object]:
        result = call_tool(
            TOOL_COMPARE,
            {"query": query},
            retrieved_at=retrieved_at,
        )
        return tool_result_to_payload(result)

    return server


def main() -> None:
    """Run the MCP server over stdio for local MCP hosts."""
    create_mcp_server().run(transport="stdio")


if __name__ == "__main__":
    main()
