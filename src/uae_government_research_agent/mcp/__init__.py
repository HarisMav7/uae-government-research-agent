"""MCP v1: official retrieval, structured extract, and deterministic calculation."""

from uae_government_research_agent.mcp.convert import MCP_STRATEGY, to_retrieved_evidence
from uae_government_research_agent.mcp.errors import McpError
from uae_government_research_agent.mcp.execute import execute_mcp_instruction
from uae_government_research_agent.mcp.select import (
    TOOL_COMPARE,
    TOOL_RETRIEVE,
    TOOL_STRUCTURED,
    select_mcp_tool,
    select_retrieval_method,
)
from uae_government_research_agent.mcp.sources import (
    OFFICIAL_SOURCES,
    PHASE1_SOURCE_ID,
    resolve_official_url,
)
from uae_government_research_agent.mcp.server import SERVER_NAME, create_mcp_server
from uae_government_research_agent.mcp.tools import (
    IMPLEMENTED_TOOLS,
    call_tool,
    compare_values,
    extract_structured_official_values,
    retrieve_official_information,
)
from uae_government_research_agent.mcp.types import (
    CalculationRecord,
    McpToolResult,
    StructuredValue,
)

__all__ = [
    "IMPLEMENTED_TOOLS",
    "MCP_STRATEGY",
    "SERVER_NAME",
    "OFFICIAL_SOURCES",
    "PHASE1_SOURCE_ID",
    "TOOL_COMPARE",
    "TOOL_RETRIEVE",
    "TOOL_STRUCTURED",
    "CalculationRecord",
    "McpError",
    "McpToolResult",
    "StructuredValue",
    "call_tool",
    "compare_values",
    "create_mcp_server",
    "execute_mcp_instruction",
    "extract_structured_official_values",
    "resolve_official_url",
    "retrieve_official_information",
    "select_mcp_tool",
    "select_retrieval_method",
    "to_retrieved_evidence",
]
