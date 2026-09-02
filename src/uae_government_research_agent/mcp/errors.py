"""Raised when an MCP tool cannot retrieve or compute a result."""


class McpError(Exception):
    """MCP v1 failed; do not treat the output as official evidence."""
