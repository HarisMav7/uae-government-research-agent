"""In-memory MCP protocol session against the official-SDK server."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Any

import httpx
from mcp.client.session import ClientSession
from mcp.shared.memory import create_connected_server_and_client_session

from uae_government_research_agent.mcp.server import create_mcp_server


@asynccontextmanager
async def connected_mcp_session(
    *,
    client: httpx.Client | None = None,
    retrieved_at: datetime | None = None,
) -> AsyncIterator[ClientSession]:
    """Yield a protocol ClientSession bound to the in-process MCP server."""
    server = create_mcp_server(client=client, retrieved_at=retrieved_at)
    async with create_connected_server_and_client_session(server) as session:
        yield session


async def call_mcp_protocol_tool(
    name: str,
    arguments: dict[str, Any] | None = None,
    *,
    client: httpx.Client | None = None,
    retrieved_at: datetime | None = None,
) -> Any:
    """Call one tool over the MCP protocol (in-memory transport)."""
    async with connected_mcp_session(
        client=client, retrieved_at=retrieved_at
    ) as session:
        return await session.call_tool(name, arguments or {})
