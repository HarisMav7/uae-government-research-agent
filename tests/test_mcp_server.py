"""Official MCP protocol server tests. HTTP is mocked; no Groq or 27-way experiment."""

from __future__ import annotations

import unittest
from datetime import datetime, timezone

import httpx

from uae_government_research_agent.evidence import to_evidence
from uae_government_research_agent.ingestion.source import VISIT_VISA_URL
from uae_government_research_agent.mcp.convert import to_retrieved_evidence
from uae_government_research_agent.mcp.payload import payload_to_tool_result
from uae_government_research_agent.mcp.protocol import (
    call_mcp_protocol_tool,
    connected_mcp_session,
)
from uae_government_research_agent.mcp.select import (
    TOOL_COMPARE,
    TOOL_RETRIEVE,
    TOOL_STRUCTURED,
)
from uae_government_research_agent.mcp.server import SERVER_NAME, create_mcp_server

ACCESS = datetime(2026, 8, 23, 18, 0, tzinfo=timezone.utc)

VISIT_VISA_HTML = """<!DOCTYPE html>
<html>
<head>
    <title>Visit visa | The Official Platform of the UAE Government</title>
</head>
<body>
    <main class="head-services">
        <h2>Visit visa</h2>
    </main>
    <main id="mainContentContainer">
        <p>This official UAE visit visa page publishes current information about visit visa types.</p>
        <p>Tourist visit visas may be issued for 30 or 60 days.</p>
        <p>Some visit visas allow a stay of 90 days.</p>
        <h6>Jobseeker visit visa</h6>
    </main>
</body>
</html>
"""


def _client_for(status_code: int = 200, html: str = VISIT_VISA_HTML) -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            status_code,
            text=html,
            headers={"content-type": "text/html; charset=utf-8"},
            request=request,
        )

    return httpx.Client(transport=httpx.MockTransport(handler))


def _payload(result: object) -> dict[str, object]:
    structured = getattr(result, "structuredContent", None)
    if isinstance(structured, dict):
        return structured
    dumped = result.model_dump(by_alias=True)  # type: ignore[union-attr]
    payload = dumped.get("structuredContent")
    if isinstance(payload, dict):
        return payload
    raise AssertionError(f"MCP tool result had no structured payload: {result!r}")


class ServerConstructionTests(unittest.TestCase):
    def test_server_uses_official_fastmcp_and_existing_tool_names(self) -> None:
        from mcp.server.fastmcp import FastMCP

        server = create_mcp_server()
        self.assertIsInstance(server, FastMCP)
        self.assertEqual(server.name, SERVER_NAME)
        tool_names = {tool.name for tool in server._tool_manager.list_tools()}
        self.assertEqual(tool_names, {TOOL_RETRIEVE, TOOL_STRUCTURED, TOOL_COMPARE})


class ProtocolTests(unittest.IsolatedAsyncioTestCase):
    async def test_protocol_lists_the_three_existing_tools(self) -> None:
        async with connected_mcp_session() as session:
            listed = await session.list_tools()
        names = {tool.name for tool in listed.tools}
        self.assertEqual(names, {TOOL_RETRIEVE, TOOL_STRUCTURED, TOOL_COMPARE})

    async def test_retrieve_official_information_over_protocol(self) -> None:
        http = _client_for()
        self.addCleanup(http.close)
        result = await call_mcp_protocol_tool(
            TOOL_RETRIEVE,
            {"query": "jobseeker visit visa", "k": 3},
            client=http,
            retrieved_at=ACCESS,
        )
        self.assertFalse(result.isError)
        payload = _payload(result)
        self.assertEqual(payload["tool_name"], TOOL_RETRIEVE)
        self.assertEqual(payload["source_url"], VISIT_VISA_URL)
        self.assertIn("jobseeker visit visa", str(payload["content"]).lower())
        self.assertEqual(payload["retrieved_at"], ACCESS.isoformat())

    async def test_extract_structured_values_over_protocol(self) -> None:
        http = _client_for()
        self.addCleanup(http.close)
        result = await call_mcp_protocol_tool(
            TOOL_STRUCTURED,
            {"query": "extract values"},
            client=http,
            retrieved_at=ACCESS,
        )
        self.assertFalse(result.isError)
        payload = _payload(result)
        values = {
            (item["label"], item["value"], item.get("unit"))
            for item in payload["structured_values"]
        }
        self.assertIn(("duration", "30", "day"), values)
        self.assertIn(("duration", "60", "day"), values)
        self.assertIn(("duration", "90", "day"), values)

    async def test_compare_values_over_protocol_is_deterministic(self) -> None:
        result = await call_mcp_protocol_tool(
            TOOL_COMPARE,
            {"query": "is 90 greater than 30"},
            retrieved_at=ACCESS,
        )
        self.assertFalse(result.isError)
        payload = _payload(result)
        calculation = payload["calculation"]
        self.assertEqual(calculation["operator"], "gt")
        self.assertEqual(calculation["result"], "true")
        self.assertIn("90", calculation["expression"])

    async def test_unknown_url_is_a_protocol_tool_error(self) -> None:
        http = _client_for()
        self.addCleanup(http.close)
        result = await call_mcp_protocol_tool(
            TOOL_RETRIEVE,
            {"url": "https://example.com/not-official"},
            client=http,
        )
        self.assertTrue(result.isError)

    async def test_unknown_tool_is_a_protocol_error(self) -> None:
        result = await call_mcp_protocol_tool("invented_government_api", {"query": "visa"})
        self.assertTrue(result.isError)

    async def test_protocol_result_enters_evidence_collection(self) -> None:
        http = _client_for()
        self.addCleanup(http.close)
        result = await call_mcp_protocol_tool(
            TOOL_RETRIEVE,
            {"query": "jobseeker visit visa"},
            client=http,
            retrieved_at=ACCESS,
        )
        payload = _payload(result)
        tool_result = payload_to_tool_result(payload)
        hits = to_retrieved_evidence(tool_result, k=1)
        self.assertEqual(len(hits), 1)
        item = to_evidence(
            hits[0],
            "current information about jobseeker visit visa",
            retrieval_method="mcp",
        )
        self.assertEqual(item.source_url, VISIT_VISA_URL)
        self.assertEqual(item.retrieval_method, "mcp")
        self.assertEqual(item.chunk.access_time, ACCESS)
        self.assertIn("jobseeker", item.text.lower())


if __name__ == "__main__":
    unittest.main()
