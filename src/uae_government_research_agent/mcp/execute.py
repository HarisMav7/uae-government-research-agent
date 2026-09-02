"""Run an MCP retrieval instruction and return retrieval hits."""

from __future__ import annotations

from datetime import datetime

import httpx

from uae_government_research_agent.mcp.convert import to_retrieved_evidence
from uae_government_research_agent.mcp.errors import McpError
from uae_government_research_agent.mcp.select import select_mcp_tool
from uae_government_research_agent.mcp.tools import call_tool
from uae_government_research_agent.retrieval.evidence import RetrievedEvidence
from uae_government_research_agent.strategy.plan import RetrievalInstruction


def execute_mcp_instruction(
    instruction: RetrievalInstruction,
    *,
    client: httpx.Client | None = None,
    retrieved_at: datetime | None = None,
) -> list[RetrievedEvidence]:
    """Select and run one MCP tool for the instruction query."""
    if not isinstance(instruction, RetrievalInstruction):
        raise McpError("A RetrievalInstruction is required.")
    tool_name = select_mcp_tool(instruction.query)
    result = call_tool(
        tool_name,
        {
            "query": instruction.query,
            "k": instruction.configuration.k,
        },
        client=client,
        retrieved_at=retrieved_at,
    )
    return to_retrieved_evidence(result, k=instruction.configuration.k)
