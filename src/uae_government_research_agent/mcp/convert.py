"""Convert MCP tool results into retrieval hits for Evidence Collection."""

from __future__ import annotations

from urllib.parse import urlparse

from uae_government_research_agent.chunking.chunk import Chunk
from uae_government_research_agent.mcp.sources import SOURCE_NAME
from uae_government_research_agent.mcp.types import McpToolResult
from uae_government_research_agent.retrieval.evidence import RetrievedEvidence

MCP_STRATEGY = "mcp"


def to_retrieved_evidence(
    result: McpToolResult,
    *,
    k: int | None = None,
) -> list[RetrievedEvidence]:
    """Copy MCP content into Chunk-backed hits. Text is not rewritten."""
    limit = k if k is not None else len(result.passages)
    passages = result.passages[:limit] if result.passages else (result.content,)
    document_id = _document_id(result)
    hits: list[RetrievedEvidence] = []
    for index, passage in enumerate(passages, start=1):
        text = passage if passage else result.content
        chunk = Chunk(
            chunk_id=f"{document_id}::{MCP_STRATEGY}::{result.tool_name}::{index:04d}",
            text=text,
            source=SOURCE_NAME if result.source_url else "Deterministic MCP calculation",
            title=result.source_title or "",
            url=result.source_url,
            section=result.tool_name,
            access_time=result.retrieved_at,
            source_document_id=document_id,
            strategy=MCP_STRATEGY,
        )
        hits.append(
            RetrievedEvidence(
                chunk=chunk,
                score=1.0,
                rank=index,
                metadata=result.metadata,
            )
        )
    return hits


def _document_id(result: McpToolResult) -> str:
    if result.source_url:
        path = urlparse(result.source_url).path.strip("/")
        if path:
            return path.replace("/", "-")
        host = urlparse(result.source_url).netloc
        if host:
            return host.replace(".", "-")
    return f"mcp-{result.tool_name}"
